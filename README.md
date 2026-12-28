# SBCODE ACE-Step

Note that there is quite a particular way of using these nodes, so do watch my tutorial video.

## Nodes

- **ACE-Step 1.5 Extract** separates a selected instrument track from input audio.
  ![](./docs/{A6D643E4-EF7D-4851-B14C-BC386FACC085}.png)

- **Synchronized Audio Preview** displays audio in a waveform player, with
  synchronized playback and seeking, and passes the same audio through its
  `audio` output. Preview nodes share a Web Audio transport: pressing Play on
  any node starts all loaded previews together, and seeking or pausing controls
  the group. Each preview has an **M** mute toggle and an exclusive **S** solo
  toggle; soloing a track unmutes it and temporarily silences the others. The
  **N** toggle peak-normalizes playback to -1 dBFS and normalizes the node's
  audio output on the next graph run. When enabled, **Save FLAC** also saves a
  normalized copy. Saved previews go to ComfyUI's `output/audio` folder with an
  automatically incremented `stem_N.flac` filename.

  ![](./docs/{F3EC42A0-DCF4-43E0-A958-F11D756D62DA}.png)

- **Merge Audio (Multi-Input)** mixes two or more audio tracks with the same
  add, mean, subtract, and multiply methods as ComfyUI's Merge Audio node.
  Connect the last available audio slot to reveal another; mean averages all
  connected tracks equally.

  ![]({A56F4151-B4CB-4500-958A-86A0DEDF5A5A}.png)
