import { create } from "zustand";

type AudioPlaybackState = {
  activePlaybackKey: string | null;
  setActivePlaybackKey: (key: string | null) => void;
};

export const useAudioPlaybackStore = create<AudioPlaybackState>((set) => ({
  activePlaybackKey: null,
  setActivePlaybackKey: (key) => set({ activePlaybackKey: key }),
}));
