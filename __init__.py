"""
ACE-Step 1.5 Extract
-------------------

Instrument extraction using ComfyUI's existing ACE-Step 1.5:
    - MODEL
    - CLIP
    - VAE

Returns an AUDIO output.

This version keeps the original source audio latent separate from
the reference-audio conditioning path.
"""

import math
import torch

import comfy.audio
import comfy.model_management
import comfy.sample

TRACKS = [
    "vocals",
    "backing_vocals",
    "drums",
    "bass",
    "guitar",
    "keyboard",
    "percussion",
    "strings",
    "synth",
    "fx",
    "brass",
    "woodwinds",
]

def print_audio_level(label, waveform):
    waveform = waveform.detach().float()

    peak = waveform.abs().max().item()
    rms = waveform.square().mean().sqrt().item()

    db_peak = 20 * math.log10(max(peak, 1e-9))
    db_rms = 20 * math.log10(max(rms, 1e-9))

    print(
        f"[ACE AUDIO LEVEL] {label}: "
        f"Peak={db_peak:.2f} dBFS, "
        f"RMS={db_rms:.2f} dBFS"
    )

def diagnose_ace_model(model, model_wrapper, diffusion_model):
    print("\n" + "=" * 60)
    print("[ACE MODEL DIAGNOSTIC]")

    print("Model patcher:", type(model).__name__)
    print("Model wrapper:", type(model_wrapper).__name__)
    print("Diffusion model:", type(diffusion_model).__name__)

    # Search ComfyUI's cached loader information for the
    # original checkpoint filename.
    candidates = []

    def collect_strings(value, depth=0):
        if depth > 6:
            return

        if isinstance(value, str):
            if ".safetensors" in value.lower():
                candidates.append(value)

        elif isinstance(value, dict):
            for v in value.values():
                collect_strings(v, depth + 1)

        elif isinstance(value, (tuple, list)):
            for v in value:
                collect_strings(v, depth + 1)

    for obj in (model, model_wrapper, diffusion_model):
        cached = getattr(obj, "cached_patcher_init", None)
        if cached is not None:
            collect_strings(cached)

    candidates = list(dict.fromkeys(candidates))

    for path in candidates:
        print("[ACE MODEL FILE]", path)

    detected = "UNKNOWN"

    for path in candidates:
        name = path.lower()

        if "acestep" not in name and "ace_step" not in name:
            continue

        if "turbo" in name:
            detected = "TURBO"
            break

        if "base" in name:
            detected = "BASE"
            break

        if "sft" in name:
            detected = "SFT"
            break

    print("[ACE MODEL VARIANT]", detected)

    if detected == "BASE":
        print("[ACE MODEL CHECK] CONFIRMED: ACE-Step BASE model")
    elif detected == "TURBO":
        print("[ACE MODEL CHECK] WARNING: TURBO model detected!")
    elif detected == "SFT":
        print("[ACE MODEL CHECK] WARNING: SFT model detected!")
    else:
        print(
            "[ACE MODEL CHECK] UNKNOWN: "
            "ComfyUI did not expose a recognisable checkpoint filename."
        )

    print("=" * 60 + "\n")

    return detected

class AceStepExtract:

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL",),
                "clip": ("CLIP",),
                "vae": ("VAE",),
                "audio": ("AUDIO",),
                "track": (TRACKS, {"default": "vocals"}),
                "steps": (
                    "INT",
                    {
                        "default": 12,
                        "min": 1,
                        "max": 200,
                    },
                ),
                "cfg": (
                    "FLOAT",
                    {
                        "default": 2.0,
                        "min": 0.0,
                        "max": 30.0,
                        "step": 0.1,
                    },
                ),
                "seed": (
                    "INT",
                    {
                        "default": 1,
                        "min": 0,
                        "max": 0xFFFFFFFFFFFFFFFF,
                    },
                ),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)

    FUNCTION = "extract"
    CATEGORY = "SBCODE/ACE-Step"

    def extract(self, model, clip, vae, audio, track, steps, cfg, seed):

        print("[ACE-Step Extract] Starting extraction")

        # -----------------------------------------------------
        # Validate input audio
        # -----------------------------------------------------

        if not isinstance(audio, dict):
            raise TypeError("Expected ComfyUI AUDIO dictionary.")

        waveform = audio.get("waveform")
        sample_rate = audio.get("sample_rate")

        if waveform is None or sample_rate is None:
            raise ValueError("Source audio is missing waveform or sample rate.")

        if waveform.ndim != 3:
            raise ValueError(
                f"Expected waveform shape [B, C, T]. Received {waveform.shape}"
            )

        if track not in TRACKS:
            raise ValueError(f"Unsupported track: {track}")

        # -----------------------------------------------------
        # Resample source audio if required
        # -----------------------------------------------------

        vae_sample_rate = getattr(
            vae,
            "audio_sample_rate",
            48000,
        )

        if sample_rate != vae_sample_rate:
            waveform = comfy.audio.resample(
                waveform,
                sample_rate,
                vae_sample_rate,
            )

        duration = waveform.shape[-1] / vae_sample_rate

        # -----------------------------------------------------
        # Encode original audio with ACE-Step VAE
        # -----------------------------------------------------

        source_latent = vae.encode(waveform.movedim(1, -1))

        print_audio_level("Original input", waveform)

        source_reconstruction = vae.decode(source_latent).movedim(-1, 1)

        print_audio_level("VAE reconstruction", source_reconstruction)

        if source_latent.ndim != 3 or source_latent.shape[1] != 64:
            raise ValueError(f"Unexpected ACE-Step latent shape: {source_latent.shape}")

        # ACE-Step context uses [B, T, 64].
        source_latent_packed = source_latent.movedim(-1, -2)

        print(
            "[ACE-Step Extract] Source latent:",
            tuple(source_latent.shape),
        )

        # -----------------------------------------------------
        # Create text conditioning
        # -----------------------------------------------------

        instruction = f"Extract the {track.upper()} track from the audio:"

        tokens = clip.tokenize(
            "",
            lyrics="",
            duration=duration,
            generate_audio_codes=False,
        )

        dit_tokenizer = getattr(clip.tokenizer, "qwen3_06b", None)
        if dit_tokenizer is None:
            raise RuntimeError(
                "ACE-Step 1.5 CLIP tokenizer does not expose its qwen3_06b tokenizer."
            )
        if not isinstance(tokens, dict) or "qwen3_06b" not in tokens:
            raise RuntimeError(
                "ACE-Step 1.5 CLIP tokenizer returned unexpected conditioning tokens."
            )

        dit_prompt = (
            f"# Instruction\n{instruction}\n\n"
            "# Caption\n\n\n"
            "# Metas\n"
            "- bpm: N/A\n"
            "- timesignature: N/A\n"
            "- keyscale: N/A\n"
            f"- duration: {int(duration)} seconds\n"
            "<|endoftext|>\n"
        )
        tokens["qwen3_06b"] = dit_tokenizer.tokenize_with_weights(
            dit_prompt,
            disable_weights=True,
            duration=duration,
        )

        positive = clip.encode_from_tokens_scheduled(tokens)

        negative = []

        for cond, metadata in positive:
            negative.append(
                [
                    torch.zeros_like(cond),
                    metadata.copy(),
                ]
            )

        # -----------------------------------------------------
        # Clone the model
        # -----------------------------------------------------

        patched_model = model.clone()

        model_wrapper = patched_model.model
        diffusion_model = model_wrapper.diffusion_model

        original_prepare_condition = diffusion_model.prepare_condition

        model_variant = diagnose_ace_model(
            patched_model,
            model_wrapper,
            diffusion_model,
        )

        if model_variant == "TURBO":
            raise RuntimeError(
                "ACE-Step Extract requires the BASE model, "
                "but a TURBO checkpoint was detected."
            )

        # -----------------------------------------------------
        # Patch prepare_condition for extraction
        # -----------------------------------------------------

        def extract_prepare_condition(
            text_hidden_states,
            text_attention_mask,
            lyric_hidden_states,
            lyric_attention_mask,
            refer_audio_acoustic_hidden_states_packed,
            refer_audio_order_mask,
            src_latents,
            chunk_masks,
            is_covers,
            precomputed_lm_hints_25Hz=None,
            audio_codes=None,
        ):

            # Encode the normal text/reference conditioning.
            encoder_hidden, encoder_mask = diffusion_model.encoder(
                text_hidden_states,
                text_attention_mask,
                lyric_hidden_states,
                lyric_attention_mask,
                refer_audio_acoustic_hidden_states_packed,
                refer_audio_order_mask,
            )

            # Keep the normal ACE-Step hint preparation.
            if precomputed_lm_hints_25Hz is not None:

                lm_hints = precomputed_lm_hints_25Hz

            else:

                if audio_codes is not None:

                    if audio_codes.shape[1] * 5 < src_latents.shape[1]:

                        target_length = math.ceil(src_latents.shape[1] / 5)

                        audio_codes = torch.nn.functional.pad(
                            audio_codes,
                            (
                                0,
                                target_length - audio_codes.shape[1],
                            ),
                            "constant",
                            35847,
                        )

                    lm_hints_5Hz = (
                        diffusion_model.tokenizer.quantizer.get_output_from_indices(
                            audio_codes,
                            dtype=text_hidden_states.dtype,
                        )
                    )

                else:

                    lm_hints_5Hz, _ = diffusion_model.tokenizer.tokenize(
                        refer_audio_acoustic_hidden_states_packed
                    )

                lm_hints = diffusion_model.detokenizer(lm_hints_5Hz)

            lm_hints = lm_hints[:, : src_latents.shape[1], :]

            # -------------------------------------------------
            # IMPORTANT EXTRACTION CHANGE
            #
            # Preserve the original source audio latent.
            # Do not replace it with reference audio.
            # -------------------------------------------------

            extraction_source = source_latent_packed.to(
                device=src_latents.device,
                dtype=src_latents.dtype,
            )

            extraction_source = extraction_source[:, : src_latents.shape[1], :]

            context_latents = torch.cat(
                [
                    extraction_source,
                    chunk_masks.to(extraction_source.dtype),
                ],
                dim=-1,
            )

            return (
                encoder_hidden,
                encoder_mask,
                context_latents,
            )

        # Apply the temporary patch.
        diffusion_model.prepare_condition = extract_prepare_condition

        # -----------------------------------------------------
        # Create empty diffusion latent
        # -----------------------------------------------------

        latent_length = source_latent.shape[-1]

        latent = torch.zeros(
            (
                source_latent.shape[0],
                64,
                latent_length,
            ),
            device=comfy.model_management.intermediate_device(),
            dtype=comfy.model_management.intermediate_dtype(),
        )

        noise = comfy.sample.prepare_noise(
            latent,
            seed,
        )

        # -----------------------------------------------------
        # Run sampling
        # -----------------------------------------------------

        try:

            samples = comfy.sample.sample(
                patched_model,
                noise,
                steps,
                cfg,
                "euler",
                "simple",
                positive,
                negative,
                latent,
                denoise=1.0,
                seed=seed,
            )

            print(
                "[ACE DEBUG] Generated latent:",
                tuple(samples.shape),
                "mean:",
                samples.float().mean().item(),
                "std:",
                samples.float().std().item(),
                "max:",
                samples.float().abs().max().item(),
            )

        finally:

            # Restore original conditioning method.
            diffusion_model.prepare_condition = original_prepare_condition

        # -----------------------------------------------------
        # Decode generated audio
        # -----------------------------------------------------

        output_waveform = vae.decode(samples).movedim(-1, 1)

        print_audio_level("Extracted output", output_waveform)

        # Do not apply arbitrary standard-deviation normalisation.
        # Preserve the decoded model output level

        output_sample_rate = getattr(
            vae,
            "audio_sample_rate_output",
            getattr(vae, "audio_sample_rate", 48000),
        )

        result = {
            "waveform": output_waveform,
            "sample_rate": output_sample_rate,
        }

        print("[ACE-Step Extract] Extraction complete")

        return (result,)


# -------------------------------------------------------------
# ComfyUI node registration
# -------------------------------------------------------------

NODE_CLASS_MAPPINGS = {
    "AceStepExtract": AceStepExtract,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "AceStepExtract": "ACE-Step 1.5 Extract",
}
