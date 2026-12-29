import { app } from "/scripts/app.js";
import { api } from "/scripts/api.js";

const NODE_NAME = "AceStepLoadAudio";
const ANNOTATION_SUFFIX = /\s+\[(?:input|output|temp)\]$/;
const SUPPORTED_EXTENSIONS = new Set([
    ".mp3",
    ".mp4",
    ".wav",
    ".ogg",
    ".opus",
    ".flac",
]);

function getFileReference(value) {
    if (typeof value !== "string" || !value) {
        return null;
    }

    const path = value.replace(ANNOTATION_SUFFIX, "").replace(/\\/g, "/");
    const separator = path.lastIndexOf("/");
    const filename = path.slice(separator + 1);
    if (!filename) {
        return null;
    }

    return {
        filename,
        subfolder: separator < 0 ? "" : path.slice(0, separator),
    };
}

function createAudioPlayer(node) {
    const fileWidget = node.widgets?.find((widget) => widget.name === "audio");
    const durationWidget = node.widgets?.find((widget) => widget.name === "duration");
    if (!fileWidget) {
        throw new Error("Load Audio (Crop) is missing its audio file input.");
    }

    const root = document.createElement("div");
    root.style.cssText =
        "display:flex;flex-direction:column;gap:6px;width:100%;box-sizing:border-box;padding:6px;background:#242424;color:#ddd;border-radius:6px;";

    const controls = document.createElement("div");
    controls.style.cssText = "display:flex;align-items:center;gap:8px;min-width:0;";

    const chooseButton = document.createElement("button");
    chooseButton.type = "button";
    chooseButton.textContent = "choose file to upload";
    chooseButton.style.cssText =
        "flex:0 0 auto;height:28px;padding:4px 8px;border:0;border-radius:4px;background:#444;color:#fff;font:12px sans-serif;cursor:pointer;";

    const filenameLabel = document.createElement("div");
    filenameLabel.textContent = "No audio file selected";
    filenameLabel.style.cssText =
        "flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:12px sans-serif;";

    const player = document.createElement("audio");
    player.controls = true;
    player.preload = "metadata";
    player.style.cssText = "display:block;width:100%;";

    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.accept = ".mp3,.mp4,.wav,.ogg,.opus,.flac";
    fileInput.hidden = true;

    const status = document.createElement("div");
    status.setAttribute("role", "status");
    status.style.cssText = "font:12px sans-serif;color:#f99;";

    let playerRequest = 0;
    let playerErrorListener = null;
    let playerMetadataListener = null;
    let uploadedFileForDuration = null;
    let durationRequest = null;

    controls.append(chooseButton, filenameLabel);
    root.append(controls, player, status, fileInput);
    root.addEventListener("pointerdown", (event) => event.stopPropagation());
    root.addEventListener("click", (event) => event.stopPropagation());

    function updatePlayer(value) {
        const request = ++playerRequest;
        if (playerErrorListener) {
            player.removeEventListener("error", playerErrorListener);
            playerErrorListener = null;
        }
        if (playerMetadataListener) {
            player.removeEventListener("loadedmetadata", playerMetadataListener);
            playerMetadataListener = null;
        }
        durationRequest = null;
        if (uploadedFileForDuration && value !== uploadedFileForDuration) {
            uploadedFileForDuration = null;
        }
        const reference = getFileReference(value);
        player.pause();
        status.textContent = "";

        if (!reference) {
            durationRequest = null;
            filenameLabel.textContent = "No audio file selected";
            player.removeAttribute("src");
            player.load();
            return;
        }

        filenameLabel.textContent = reference.filename;
        const params = new URLSearchParams({
            filename: reference.filename,
            subfolder: reference.subfolder,
            type: "input",
        });
        if (uploadedFileForDuration === value) {
            durationRequest = request;
        }
        player.src = api.apiURL(`/view?${params}`);
        playerErrorListener = () => {
            if (request === playerRequest) {
                status.textContent = "This file could not be played in the browser.";
                if (durationRequest === request) {
                    durationRequest = null;
                    uploadedFileForDuration = null;
                }
            }
        };
        player.addEventListener("error", playerErrorListener);
        playerMetadataListener = () => {
            if (request !== playerRequest) {
                return;
            }
            status.textContent = "";

            if (durationRequest !== request) {
                return;
            }
            durationRequest = null;
            uploadedFileForDuration = null;
            const duration = player.duration;
            if (!durationWidget || !Number.isFinite(duration) || duration <= 0) {
                return;
            }

            const previousValue = durationWidget.value;
            durationWidget.value = duration;
            durationWidget.callback?.(Math.ceil(duration));
            node.onWidgetChanged?.(
                durationWidget.name,
                duration,
                previousValue,
                durationWidget
            );
            //alert(Math.ceil(duration));
            node.graph?.setDirtyCanvas(true);
        };
        player.addEventListener("loadedmetadata", playerMetadataListener);
        player.load();
    }

    chooseButton.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", async () => {
        const file = fileInput.files?.[0];
        fileInput.value = "";
        if (!file) {
            return;
        }

        const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
        if (!SUPPORTED_EXTENSIONS.has(extension)) {
            status.textContent =
                "Choose an MP3, MP4, WAV, OGG, OPUS, or FLAC file.";
            return;
        }

        chooseButton.disabled = true;
        status.textContent = "Uploading audio...";
        try {
            const formData = new FormData();
            formData.append("image", file);
            const response = await api.fetchApi("/upload/image", {
                method: "POST",
                body: formData,
            });
            if (!response.ok) {
                throw new Error(`Upload failed (${response.status}).`);
            }

            const uploaded = await response.json();
            if (typeof uploaded.name !== "string") {
                throw new Error("Upload response did not include a filename.");
            }
            const value = uploaded.subfolder
                ? `${uploaded.subfolder}/${uploaded.name}`
                : uploaded.name;
            const values = fileWidget.options?.values;
            if (Array.isArray(values) && !values.includes(value)) {
                values.push(value);
            }

            uploadedFileForDuration = value;
            const previousValue = fileWidget.value;
            fileWidget.value = value;
            const previousPlayerRequest = playerRequest;
            fileWidget.callback?.(value);
            if (playerRequest === previousPlayerRequest) {
                updatePlayer(value);
            }
            node.onWidgetChanged?.(
                fileWidget.name,
                value,
                previousValue,
                fileWidget
            );
            node.graph?.setDirtyCanvas(true);
            status.textContent = "";
        } catch (error) {
            status.textContent = `Upload failed: ${error.message}`;
            console.error("Audio file upload failed:", error);
        } finally {
            chooseButton.disabled = false;
        }
    });

    const originalCallback = fileWidget.callback;
    fileWidget.callback = function (...args) {
        const result = originalCallback?.apply(this, args);
        updatePlayer(args[0]);
        return result;
    };
    updatePlayer(fileWidget.value);

    const widget = node.addDOMWidget("audio_player", "AceStepLoadAudioPlayer", root, {
        serialize: false,
        hideOnZoom: false,
        getHeight: () => 102,
        getMinHeight: () => 102,
        margin: 6,
        vueNodeRenderer: "dom",
    });
    widget.computeSize = () => [320, 102];

    return {
        refresh() {
            updatePlayer(fileWidget.value);
        },
        dispose() {
            playerRequest++;
            if (playerErrorListener) {
                player.removeEventListener("error", playerErrorListener);
                playerErrorListener = null;
            }
            if (playerMetadataListener) {
                player.removeEventListener("loadedmetadata", playerMetadataListener);
                playerMetadataListener = null;
            }
            uploadedFileForDuration = null;
            durationRequest = null;
            player.pause();
            player.removeAttribute("src");
            player.load();
        },
    };
}

app.registerExtension({
    name: "SBCODE.AceStepLoadAudio",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== NODE_NAME) {
            return;
        }

        const originalOnNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = originalOnNodeCreated?.apply(this, arguments);
            this.aceStepLoadAudioPlayer = createAudioPlayer(this);
            return result;
        };

        const originalOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            const result = originalOnConfigure?.apply(this, arguments);
            this.aceStepLoadAudioPlayer?.refresh();
            return result;
        };

        const originalOnRemoved = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            this.aceStepLoadAudioPlayer?.dispose();
            return originalOnRemoved?.apply(this, arguments);
        };
    },
});
