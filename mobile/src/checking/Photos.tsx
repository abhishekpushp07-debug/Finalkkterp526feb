import { Image } from "expo-image";
import { Images, X } from "@/src/icons";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, BackHandler, FlatList, ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { FadeIn, FadeOut } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import type { Photo, PhotoList } from "@/src/checking/types";
import { call } from "@/src/door";
import { useLoad } from "@/src/shell";
import { motion, radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const BLACK = "#000000";
const WHITE = "#FFFFFF";

/** Photo bytes stay in memory only: read with the Bearer, kept as a data address in component state. */
async function toUri(res: Response): Promise<string> {
  const type = res.headers.get("Content-Type") ?? "image/jpeg";
  const bytes = new Uint8Array(await res.arrayBuffer());
  let text = "";
  for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return `data:${type};base64,${btoa(text)}`;
}

function useBytes(path: string, onRefused?: () => void) {
  const [got, setGot] = useState<{ path: string; uri: string | null } | null>(null);
  useEffect(() => {
    let live = true;
    void call<string>(path, undefined, toUri).then((a) => {
      if (!live) return;
      if (a.kind === "ok") setGot({ path, uri: a.data });
      else if (a.kind === "line") {
        setGot({ path, uri: null });
        if (!a.again) onRefused?.();
      }
    });
    return () => {
      live = false;
    };
  }, [path, onRefused]);
  return got?.path === path ? got.uri : undefined;
}

function Thumb({ photo, onPress, onRefused, testID }: { photo: Photo; onPress: () => void; onRefused: () => void; testID: string }) {
  const { colors } = useTheme();
  const uri = useBytes(photo.thumb, onRefused);
  return (
    <Press testID={testID} label={photo.name ?? "Photo"} onPress={onPress} style={[s.thumb, { borderColor: colors.rim, backgroundColor: colors.surfaceTertiary }]}>
      {uri ? <Image source={{ uri }} contentFit="cover" style={s.fill} /> : uri === null ? <Images size={20} color={colors.muted} /> : <ActivityIndicator color={colors.teal} />}
    </Press>
  );
}

export function PhotoStrip({ path, reopen, onView }: { path: string; reopen: () => Promise<void>; onView: (photos: Photo[], index: number) => void }) {
  const { colors } = useTheme();
  const [list, again] = useLoad<PhotoList>(path);
  const renewed = useRef(false);
  const [round, setRound] = useState(0);
  const expired = useCallback(() => {
    if (renewed.current) return;
    renewed.current = true;
    void reopen().then(() => {
      again();
      setRound(1);
    });
  }, [reopen, again]);
  useEffect(() => {
    if (list.kind === "refused") expired();
  }, [list.kind, expired]);
  if (list.kind !== "ok" || list.data.photos.length === 0) return null;
  const photos = list.data.photos;
  return (
    <GlassCard testID="entry-photos" style={s.strip}>
      <View style={s.head}>
        <Images size={16} color={colors.teal} />
        <Txt v="label" style={s.grow}>
          Photos
        </Txt>
        <Txt v="caption" muted testID="entry-photos-count">
          {String(list.data.count)}
        </Txt>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.thumbs}>
        {photos.map((p, i) => (
          <Thumb key={`${p.id}-${round}`} photo={p} testID={`entry-photo-${i}`} onPress={() => onView(photos, i)} onRefused={expired} />
        ))}
      </ScrollView>
    </GlassCard>
  );
}

function Original({ photo, width, height }: { photo: Photo; width: number; height: number }) {
  const uri = useBytes(photo.original);
  return (
    <View style={[s.page, { width, height }]}>
      {uri ? <Image source={{ uri }} contentFit="contain" style={s.fill} /> : uri === null ? <Images size={28} color={WHITE} /> : <ActivityIndicator color={WHITE} />}
    </View>
  );
}

export function PhotoViewer({ photos, start, onClose }: { photos: Photo[]; start: number; onClose: () => void }) {
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const [at, setAt] = useState(start);
  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      onClose();
      return true;
    });
    return () => sub.remove();
  }, [onClose]);
  return (
    <Animated.View entering={FadeIn.duration(motion.base)} exiting={FadeOut.duration(motion.fast)} style={[StyleSheet.absoluteFill, s.viewer]} testID="photo-viewer">
      <FlatList
        testID="photo-viewer-pages"
        data={photos}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        initialScrollIndex={start}
        getItemLayout={(_, i) => ({ length: width, offset: width * i, index: i })}
        keyExtractor={(p) => p.id}
        onMomentumScrollEnd={(e) => setAt(Math.round(e.nativeEvent.contentOffset.x / width))}
        onScroll={(e) => setAt(Math.round(e.nativeEvent.contentOffset.x / width))}
        scrollEventThrottle={64}
        renderItem={({ item }) => <Original photo={item} width={width} height={height} />}
      />
      <View style={[s.viewerTop, { top: insets.top + space.sm }]}>
        <Txt v="label" color={WHITE} testID="photo-viewer-count">
          {`${at + 1} / ${photos.length}`}
        </Txt>
        <Press testID="photo-viewer-close" label="Close" slop={8} onPress={onClose} style={s.close}>
          <X size={22} color={WHITE} />
        </Press>
      </View>
    </Animated.View>
  );
}

const s = StyleSheet.create({
  strip: { padding: space.lg, gap: space.md },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  thumbs: { gap: space.sm },
  thumb: { width: 76, height: 76, borderRadius: radius.sm, borderWidth: 1, overflow: "hidden", alignItems: "center", justifyContent: "center" },
  fill: { width: "100%", height: "100%" },
  viewer: { backgroundColor: BLACK },
  page: { alignItems: "center", justifyContent: "center" },
  viewerTop: { position: "absolute", left: space.lg, right: space.lg, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  close: { width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(255,255,255,0.16)" },
});
