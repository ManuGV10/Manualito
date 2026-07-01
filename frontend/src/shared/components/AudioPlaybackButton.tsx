import { useEffect, useMemo, useState } from "react";
import { setAudioModeAsync, useAudioPlayer, useAudioPlayerStatus } from "expo-audio";
import { Button, Text, useTheme } from "react-native-paper";
import { View } from "react-native";

import type { ManualAudio } from "@/features/manuals/types/manual.types";
import { API_URL } from "@/shared/utils/env";
import { useAudioPlaybackStore } from "@/shared/store/audio-playback.store";

type AudioPlaybackButtonProps = {
  playbackKey: string;
  fetchAudio: () => Promise<ManualAudio>;
  label: string;
  compact?: boolean;
  sourceVersion?: string | null;
};

export function AudioPlaybackButton({
  playbackKey,
  fetchAudio,
  label,
  compact = false,
  sourceVersion = null,
}: AudioPlaybackButtonProps) {
  const theme = useTheme();
  const activePlaybackKey = useAudioPlaybackStore((state) => state.activePlaybackKey);
  const setActivePlaybackKey = useAudioPlaybackStore((state) => state.setActivePlaybackKey);
  const [audioSource, setAudioSource] = useState<string | null>(null);
  const [loadedSource, setLoadedSource] = useState<string | null>(null);
  const [isResolving, setIsResolving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pendingAutoplay, setPendingAutoplay] = useState(false);
  const player = useAudioPlayer(null, { updateInterval: 250, crossOrigin: "anonymous" });
  const status = useAudioPlayerStatus(player);

  useEffect(() => {
    void setAudioModeAsync({
      playsInSilentMode: true,
      shouldPlayInBackground: false,
      interruptionMode: "mixWithOthers",
      allowsRecording: false,
      shouldRouteThroughEarpiece: false,
    }).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (activePlaybackKey !== playbackKey && status.playing) {
      player.pause();
    }
  }, [activePlaybackKey, playbackKey, player, status.playing]);

  useEffect(() => {
    if (pendingAutoplay && status.isLoaded) {
      player.play();
      setPendingAutoplay(false);
      setActivePlaybackKey(playbackKey);
    }
  }, [pendingAutoplay, playbackKey, player, setActivePlaybackKey, status.isLoaded]);

  useEffect(() => {
    if (status.didJustFinish && activePlaybackKey === playbackKey) {
      setActivePlaybackKey(null);
    }
  }, [activePlaybackKey, playbackKey, setActivePlaybackKey, status.didJustFinish]);

  useEffect(() => {
    return () => {
      if (activePlaybackKey === playbackKey) {
        setActivePlaybackKey(null);
      }
    };
  }, [activePlaybackKey, playbackKey, setActivePlaybackKey]);

  useEffect(() => {
    setAudioSource(null);
    setLoadedSource(null);
    setPendingAutoplay(false);
    setError(null);
    if (activePlaybackKey === playbackKey) {
      player.pause();
      setActivePlaybackKey(null);
    }
  }, [playbackKey, player, setActivePlaybackKey, sourceVersion]);

  const isPlaying = status.playing && activePlaybackKey === playbackKey;
  const icon = isPlaying ? "pause" : "play";
  const resolvedAudioSource = useMemo(
    () => (audioSource?.startsWith("http") ? audioSource : audioSource ? `${API_URL}${audioSource}` : null),
    [audioSource],
  );

  const handlePress = async () => {
    if (isPlaying) {
      player.pause();
      setActivePlaybackKey(null);
      return;
    }

    try {
      setError(null);

      let nextSource = resolvedAudioSource;
      if (!nextSource) {
        setIsResolving(true);
        const response = await fetchAudio();
        nextSource = response.audio_url.startsWith("http")
          ? response.audio_url
          : `${API_URL}${response.audio_url}`;
        setAudioSource(response.audio_url);
        setIsResolving(false);
      }

      if (!nextSource) {
        throw new Error("No se pudo resolver el audio TTS.");
      }

      if (loadedSource !== nextSource) {
        player.replace({ uri: nextSource });
        setLoadedSource(nextSource);
        setPendingAutoplay(true);
        return;
      }

      if (status.didJustFinish) {
        await player.seekTo(0);
      }

      player.play();
      setActivePlaybackKey(playbackKey);
    } catch (playbackError) {
      setIsResolving(false);
      setPendingAutoplay(false);
      setActivePlaybackKey(null);
      setError(
        playbackError instanceof Error
          ? playbackError.message
          : "No se pudo reproducir el audio.",
      );
    }
  };

  return (
    <View style={{ gap: 8, alignItems: compact ? "flex-start" : "stretch" }}>
      {compact ? (
        <Button
          mode="text"
          onPress={() => {
            void handlePress();
          }}
          icon={icon}
          loading={isResolving}
          disabled={isResolving}
          compact
        >
          {label}
        </Button>
      ) : (
        <Button
          mode="contained-tonal"
          onPress={() => {
            void handlePress();
          }}
          icon={icon}
          loading={isResolving}
          disabled={isResolving}
        >
          {label}
        </Button>
      )}
      {error ? (
        <Text variant="bodySmall" style={{ color: theme.colors.error }}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}
