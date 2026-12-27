# AceStep1.5 Extract

Note that there is quite a particular way of using these nodes, so do watch my tutorial video.

## Nodes

- **ACE-Step 1.5 Extract** separates a selected instrument track from input audio.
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
