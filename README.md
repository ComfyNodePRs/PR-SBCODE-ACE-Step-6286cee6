# SBCODE ACE-Step

Note that there is quite a particular way of using these nodes, so do watch my tutorial video.

## **ACE-Step 1.5 Extract**

![](./docs/{A6D643E4-EF7D-4851-B14C-BC386FACC085}.png)

- separates a selected instrument track from input audio.

## **Synchronized Audio Preview**

![](./docs/{F3EC42A0-DCF4-43E0-A958-F11D756D62DA}.png)

- displays audio in a waveform player, with synchronized playback and seeking, and passes the same audio through its `audio` output.
- Preview nodes share a Web Audio transport: pressing Play on
  any node starts all loaded previews together, and seeking or pausing controls
  the group.
- Each preview has an **M** mute toggle and a **S** solo toggle;
- The **N** toggle peak-normalizes playback to -1 dBFS and normalizes the node's
  audio output on the next graph run. When enabled, **Save FLAC** also saves a
  normalized copy.
- Saved previews go to ComfyUI's `output/audio` folder with an
  automatically incremented `stem_N.flac` filename.

## **Merge Audio (Multi-Input)**

![](./docs/{A56F4151-B4CB-4500-958A-86A0DEDF5A5A}.png)

- Mixes two or more audio tracks with the same add, mean, subtract, and multiply methods as ComfyUI's Merge Audio node.
- Connect the last available audio slot to reveal another; mean averages all
  connected tracks equally.

## Required Models

Download these models and place into the correct folders.

- [acestep_v1.5_xl_base_bf16.safetensors](https://huggingface.co/Sean-Bradley/ComfyUI/tree/main/models/diffusion_models) (9.97 GB)
- [qwen_0.6b_ace15.safetensors](https://huggingface.co/Sean-Bradley/ComfyUI/tree/main/models/text_encoders) (1.1 GB)
- [qwen_4b_ace15.safetensors](https://huggingface.co/Sean-Bradley/ComfyUI/tree/main/models/text_encoders) (8.38 GB)
- [ace_1.5_vae.safetensors](https://huggingface.co/Sean-Bradley/ComfyUI/tree/main/models/vae) (337 MB)

```text
📂 ComfyUI/
├── 📂 models/
│   ├── 📂 diffusion_models/
│   │   └── acestep_v1.5_xl_base_bf16.safetensors
│   ├── 📂 text_encoders/
│   │   ├── qwen_0.6b_ace15.safetensors
│   │   └── qwen_4b_ace15.safetensors
│   └── 📂 vae/
│       └── ace_1.5_vae.safetensors
```

## Example Usage

![](./docs/{6053C75D-ECAF-45FD-8829-4FECB1BD2541}.png)
