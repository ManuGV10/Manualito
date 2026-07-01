import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import {
  AccessibilityInfo,
  Animated,
  Easing,
  Platform,
  Pressable,
  View,
} from "react-native";
import { Button, Text, useTheme } from "react-native-paper";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import { AppLogo } from "@/shared/components/AppLogo";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import type { TranslationKey } from "@/shared/i18n";

type Translator = (key: TranslationKey) => string;

type ActionHandlers = {
  onGuest: () => void;
  onLogin: () => void;
  onRegister: () => void;
};

type LayoutMode = {
  isDesktop: boolean;
  isTablet: boolean;
};

type CategoryItem = {
  label: string;
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
};

const categoryItems: CategoryItem[] = [
  { label: "Mazos", icon: "cards-playing-outline" },
  { label: "Tableros", icon: "view-grid-outline" },
  { label: "Miniaturas", icon: "chess-rook" },
  { label: "Campañas", icon: "map-marker-path" },
  { label: "Cooperativos", icon: "account-group-outline" },
  { label: "Eurogames", icon: "bank-outline" },
  { label: "Expansiones", icon: "puzzle-outline" },
  { label: "Losetas", icon: "grid-large" },
  { label: "Dados", icon: "dice-multiple" },
  { label: "Cartas", icon: "cards-outline" },
];

const demoStages = [
  {
    icon: "file-document-outline" as const,
    titleKey: "landing.demoStageUploadTitle" as const,
    bodyKey: "landing.demoStageUploadBody" as const,
  },
  {
    icon: "text-box-search-outline" as const,
    titleKey: "landing.demoStageProcessTitle" as const,
    bodyKey: "landing.demoStageProcessBody" as const,
  },
  {
    icon: "book-open-page-variant-outline" as const,
    titleKey: "landing.demoStageSummaryTitle" as const,
    bodyKey: "landing.demoStageSummaryBody" as const,
  },
  {
    icon: "message-badge-outline" as const,
    titleKey: "landing.demoStageAnswerTitle" as const,
    bodyKey: "landing.demoStageAnswerBody" as const,
  },
];

export function LandingHeader({
  t,
  isDesktop,
  onGuest,
  onLogin,
  onRegister,
}: {
  t: Translator;
  isDesktop: boolean;
} & Pick<ActionHandlers, "onGuest" | "onLogin" | "onRegister">) {
  return (
    <View
      style={{
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 16,
      }}
    >
      <AppLogo />
      <View style={{ flexDirection: "row", alignItems: "center", gap: isDesktop ? 14 : 8 }}>
        {isDesktop ? (
          <Button mode="text" onPress={onGuest}>
            {t("landing.guest")}
          </Button>
        ) : null}
        <Button mode="text" onPress={onLogin}>
          {t("landing.login")}
        </Button>
        <Button mode="contained" onPress={onRegister}>
          {t("landing.register")}
        </Button>
      </View>
    </View>
  );
}

export function LandingHero({
  t,
  layout,
  actions,
}: {
  t: Translator;
  layout: LayoutMode;
  actions: ActionHandlers;
}) {
  const theme = useTheme();
  const reduceMotion = useReducedMotion();
  const opacity = useRef(new Animated.Value(reduceMotion ? 1 : 0)).current;
  const translateY = useRef(new Animated.Value(reduceMotion ? 0 : 18)).current;

  useEffect(() => {
    if (reduceMotion) {
      opacity.setValue(1);
      translateY.setValue(0);
      return;
    }

    Animated.parallel([
      Animated.timing(opacity, {
        toValue: 1,
        duration: 520,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: Platform.OS !== "web",
      }),
      Animated.timing(translateY, {
        toValue: 0,
        duration: 540,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: Platform.OS !== "web",
      }),
    ]).start();
  }, [opacity, reduceMotion, translateY]);

  return (
    <Animated.View style={{ opacity, transform: [{ translateY }] }}>
      <View
        style={{
          alignItems: "center",
          gap: 22,
          paddingTop: layout.isDesktop ? 18 : 8,
          paddingBottom: layout.isDesktop ? 4 : 0,
        }}
      >
        <View
          style={{
            alignSelf: "center",
            paddingHorizontal: 14,
            paddingVertical: 9,
            borderRadius: 999,
            backgroundColor: theme.dark ? "rgba(123,203,188,0.13)" : "rgba(20,105,94,0.13)",
            borderWidth: 1,
            borderColor: theme.dark ? "rgba(123,203,188,0.2)" : "rgba(20,105,94,0.17)",
          }}
        >
          <Text
            variant="labelLarge"
            style={{
              color: theme.colors.primary,
              textTransform: "uppercase",
              letterSpacing: 1.1,
            }}
          >
            {t("landing.ribbon")}
          </Text>
        </View>

        <View style={{ gap: 14, maxWidth: layout.isDesktop ? 820 : 640, alignItems: "center" }}>
          <Text
            variant={layout.isDesktop ? "displayLarge" : layout.isTablet ? "displayMedium" : "displaySmall"}
            style={{ color: theme.colors.onSurface, textAlign: "center" }}
          >
            {t("landing.headline")}
          </Text>
          <Text
            variant={layout.isDesktop ? "headlineSmall" : "bodyLarge"}
            style={{ color: theme.colors.onSurfaceVariant, textAlign: "center" }}
          >
            {t("landing.subtitle")}
          </Text>
        </View>

        <View
          style={{
            flexDirection: layout.isDesktop ? "row" : "column",
            alignItems: layout.isDesktop ? "center" : "stretch",
            justifyContent: "center",
            gap: 12,
          }}
        >
          <Button
            mode="contained"
            onPress={actions.onGuest}
            contentStyle={{ minHeight: 58, paddingHorizontal: 12 }}
            labelStyle={{ fontSize: 17, fontWeight: "800" }}
          >
            {t("landing.primaryCta")}
          </Button>
          <Button
            mode="contained-tonal"
            onPress={actions.onRegister}
            contentStyle={{ minHeight: 58, paddingHorizontal: 12 }}
            labelStyle={{ fontSize: 17, fontWeight: "700" }}
          >
            {t("landing.secondaryCta")}
          </Button>
        </View>
      </View>
    </Animated.View>
  );
}

export function LandingCategoryMarquee({
  t,
  isDesktop,
}: {
  t: Translator;
  isDesktop: boolean;
}) {
  const theme = useTheme();
  const reduceMotion = useReducedMotion();
  const translate = useRef(new Animated.Value(0)).current;
  const track = useMemo(() => [...categoryItems, ...categoryItems], []);

  useEffect(() => {
    if (!isDesktop || reduceMotion) {
      translate.stopAnimation();
      translate.setValue(0);
      return;
    }

    const itemWidth = 156;
    const cycleWidth = categoryItems.length * itemWidth;
    const animation = Animated.loop(
      Animated.timing(translate, {
        toValue: -cycleWidth,
        duration: 24000,
        easing: Easing.linear,
        useNativeDriver: Platform.OS !== "web",
      }),
    );
    animation.start();

    return () => {
      animation.stop();
      translate.stopAnimation();
      translate.setValue(0);
    };
  }, [isDesktop, reduceMotion, translate]);

  return (
    <View style={{ gap: 12 }}>
      <Text
        variant="labelLarge"
        style={{
          color: theme.colors.onSurfaceVariant,
          textTransform: "uppercase",
          letterSpacing: 1.1,
        }}
      >
        {t("landing.marqueeLabel")}
      </Text>

      {isDesktop ? (
        <View style={{ overflow: "hidden", borderRadius: 26, paddingVertical: 4 }}>
          <View
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              left: 0,
              width: 88,
              zIndex: 2,
              backgroundColor: theme.dark ? "rgba(5,5,5,0.94)" : "rgba(247,244,239,0.94)",
            }}
          />
          <View
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              right: 0,
              width: 88,
              zIndex: 2,
              backgroundColor: theme.dark ? "rgba(5,5,5,0.94)" : "rgba(247,244,239,0.94)",
            }}
          />
          <Animated.View
            style={{
              flexDirection: "row",
              gap: 12,
              transform: [{ translateX: translate }],
            }}
          >
            {track.map((item, index) => (
              <CategoryChip key={`${item.label}-${index}`} item={item} />
            ))}
          </Animated.View>
        </View>
      ) : (
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 10 }}>
          {categoryItems.map((item) => (
            <CategoryChip key={item.label} item={item} compact />
          ))}
        </View>
      )}
    </View>
  );
}

export function LandingProductDemo({
  t,
  layout,
}: {
  t: Translator;
  layout: LayoutMode;
}) {
  const theme = useTheme();
  const reduceMotion = useReducedMotion();
  const pulse = useRef(new Animated.Value(1)).current;
  const [activeStageIndex, setActiveStageIndex] = useState(0);
  const [isAutoRotating, setIsAutoRotating] = useState(!reduceMotion);
  const stageTransition = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    if (reduceMotion) {
      pulse.setValue(1);
      return;
    }

    const animation = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, {
          toValue: 1.08,
          duration: 1000,
          easing: Easing.inOut(Easing.quad),
          useNativeDriver: Platform.OS !== "web",
        }),
        Animated.timing(pulse, {
          toValue: 1,
          duration: 1000,
          easing: Easing.inOut(Easing.quad),
          useNativeDriver: Platform.OS !== "web",
        }),
      ]),
    );

    animation.start();
    return () => animation.stop();
  }, [pulse, reduceMotion]);

  useEffect(() => {
    setIsAutoRotating(!reduceMotion);
  }, [reduceMotion]);

  useEffect(() => {
    if (!isAutoRotating || reduceMotion) {
      return;
    }

    const interval = setInterval(() => {
      setActiveStageIndex((current) => (current + 1) % demoStages.length);
    }, 7000);

    return () => clearInterval(interval);
  }, [isAutoRotating, reduceMotion]);

  useEffect(() => {
    if (reduceMotion) {
      stageTransition.setValue(1);
      return;
    }

    stageTransition.setValue(0.88);
    Animated.timing(stageTransition, {
      toValue: 1,
      duration: 220,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: Platform.OS !== "web",
    }).start();
  }, [activeStageIndex, reduceMotion, stageTransition]);

  return (
    <View style={{ gap: 18 }}>
      <SectionHeading
        eyebrow={t("landing.demoEyebrow")}
        title={t("landing.demoTitle")}
        subtitle={t("landing.demoSubtitle")}
      />

      <View
        style={{
          flexDirection: layout.isDesktop ? "row" : "column",
          gap: 18,
          alignItems: "stretch",
        }}
      >
        <SurfaceCard
          tone="default"
          style={{ flex: layout.isDesktop ? 0.82 : undefined, padding: 22 }}
          contentStyle={{ gap: 12 }}
        >
          {demoStages.map((stage, index) => {
            const active = index === activeStageIndex;
            return (
              <Pressable
                key={stage.titleKey}
                onPress={() => {
                  setActiveStageIndex(index);
                  setIsAutoRotating(false);
                }}
                style={{
                  padding: 14,
                  borderRadius: 20,
                  borderWidth: 1,
                  borderColor: active
                    ? theme.dark
                      ? "rgba(123,203,188,0.28)"
                      : "rgba(20,105,94,0.24)"
                    : theme.colors.outlineVariant,
                  backgroundColor: active
                    ? theme.dark
                      ? "rgba(123,203,188,0.10)"
                      : "rgba(20,105,94,0.08)"
                    : theme.dark
                      ? "#131515"
                      : "#fffdf9",
                  gap: 8,
                }}
              >
                <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
                  <View
                    style={{
                      width: 40,
                      height: 40,
                      borderRadius: 15,
                      alignItems: "center",
                      justifyContent: "center",
                      backgroundColor: active
                        ? theme.dark
                          ? "rgba(255,255,255,0.10)"
                          : "rgba(20,105,94,0.12)"
                        : theme.dark
                          ? "rgba(255,255,255,0.05)"
                          : "rgba(18,17,17,0.05)",
                    }}
                  >
                    <MaterialCommunityIcons
                      name={stage.icon}
                      size={20}
                      color={active ? theme.colors.primary : theme.colors.onSurfaceVariant}
                    />
                  </View>
                  <Text
                    variant="labelLarge"
                    style={{
                      color: active ? theme.colors.primary : theme.colors.onSurfaceVariant,
                      letterSpacing: 0.5,
                    }}
                  >
                    0{index + 1}
                  </Text>
                </View>
                <Text variant="titleMedium" style={{ color: theme.colors.onSurface }}>
                  {t(stage.titleKey)}
                </Text>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  {t(stage.bodyKey)}
                </Text>
              </Pressable>
            );
          })}
        </SurfaceCard>

        <SurfaceCard
          tone="default"
          style={{
            flex: 1,
            minWidth: 0,
            padding: layout.isDesktop ? 28 : 20,
            borderRadius: 32,
            overflow: "hidden",
            backgroundColor: theme.dark ? "#0f1111" : "#fbf8f3",
            minHeight: layout.isDesktop ? 560 : undefined,
          }}
          contentStyle={{ gap: 18 }}
        >
          <View
            style={{
              position: "absolute",
              top: -56,
              right: -44,
              width: 180,
              height: 180,
              borderRadius: 999,
              backgroundColor: theme.dark ? "rgba(123,203,188,0.08)" : "rgba(20,105,94,0.10)",
            }}
          />

          <Animated.View
            style={
              reduceMotion
                ? undefined
                : {
                    opacity: stageTransition,
                    transform: [
                      {
                        translateY: stageTransition.interpolate({
                          inputRange: [0.88, 1],
                          outputRange: [10, 0],
                        }),
                      },
                    ],
              }
            }
          >
            <View style={{ gap: 6, marginBottom: 10 }}>
              <View
                style={{
                  flexDirection: "row",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                }}
              >
                <Text
                  variant="labelLarge"
                  style={{
                    color: theme.colors.primary,
                    textTransform: "uppercase",
                    letterSpacing: 1.1,
                  }}
                >
                  {t("landing.mockupEyebrow")}
                </Text>
                {!reduceMotion ? (
                  <Pressable
                    onPress={() => setIsAutoRotating((current) => !current)}
                    style={{
                      paddingHorizontal: 10,
                      paddingVertical: 6,
                      borderRadius: 999,
                      borderWidth: 1,
                      borderColor: theme.colors.outlineVariant,
                      backgroundColor: isAutoRotating
                        ? theme.dark
                          ? "rgba(123,203,188,0.10)"
                          : "rgba(20,105,94,0.10)"
                        : theme.dark
                          ? "rgba(255,255,255,0.04)"
                          : "rgba(18,17,17,0.04)",
                    }}
                  >
                    <Text variant="labelMedium" style={{ color: theme.colors.onSurfaceVariant }}>
                      {isAutoRotating ? t("landing.demoModeAuto") : t("landing.demoModeManual")}
                    </Text>
                  </Pressable>
                ) : null}
              </View>
              <Text variant="headlineSmall" style={{ color: theme.colors.onSurface }}>
                {t(demoStages[activeStageIndex].titleKey)}
              </Text>
              <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
                {t(demoStages[activeStageIndex].bodyKey)}
              </Text>
            </View>

            <View style={{ flexDirection: "row", alignItems: "center", gap: 8, marginBottom: 16 }}>
              {demoStages.map((stage, index) => {
                const active = index === activeStageIndex;
                return (
                  <Pressable
                    key={`demo-dot-${stage.titleKey}`}
                    onPress={() => {
                      setActiveStageIndex(index);
                      setIsAutoRotating(false);
                    }}
                    style={{
                      width: active ? 24 : 10,
                      height: 10,
                      borderRadius: 999,
                      backgroundColor: active ? theme.colors.primary : theme.colors.outline,
                      opacity: active ? 1 : 0.55,
                    }}
                  />
                );
              })}
            </View>

            <DemoStagePreview
              t={t}
              stageIndex={activeStageIndex}
              pulse={pulse}
              reduceMotion={reduceMotion}
            />
          </Animated.View>
        </SurfaceCard>
      </View>
    </View>
  );
}

export function LandingHowItWorks({
  t,
  layout,
}: {
  t: Translator;
  layout: LayoutMode;
}) {
  return (
    <View style={{ gap: 18 }}>
      <SectionHeading
        eyebrow={t("landing.processEyebrow")}
        title={t("landing.processTitle")}
        subtitle={t("landing.processSubtitle")}
      />
      <View
        style={{
          flexDirection: layout.isDesktop ? "row" : "column",
          gap: 16,
        }}
      >
        <BenefitCard
          index="01"
          icon="book-open-page-variant-outline"
          title={t("landing.benefitCard1Title")}
          body={t("landing.benefitCard1Body")}
          fixedHeight={layout.isDesktop ? 292 : undefined}
        />
        <BenefitCard
          index="02"
          icon="message-badge-outline"
          title={t("landing.benefitCard2Title")}
          body={t("landing.benefitCard2Body")}
          fixedHeight={layout.isDesktop ? 292 : undefined}
        />
        <BenefitCard
          index="03"
          icon="layers-triple-outline"
          title={t("landing.benefitCard3Title")}
          body={t("landing.benefitCard3Body")}
          fixedHeight={layout.isDesktop ? 292 : undefined}
        />
        <BenefitCard
          index="04"
          icon="volume-high"
          title={t("landing.benefitCard4Title")}
          body={t("landing.benefitCard4Body")}
          accent
          fixedHeight={layout.isDesktop ? 292 : undefined}
        />
      </View>
    </View>
  );
}

export function LandingFinalCta({
  t,
  layout,
  actions,
}: {
  t: Translator;
  layout: LayoutMode;
  actions: Pick<ActionHandlers, "onRegister" | "onGuest">;
}) {
  const theme = useTheme();

  return (
    <SurfaceCard
      tone="muted"
      style={{
        padding: layout.isDesktop ? 34 : 24,
        overflow: "hidden",
      }}
      contentStyle={{ gap: 18 }}
    >
      <View
        style={{
          position: "absolute",
          top: -54,
          right: -34,
          width: 180,
          height: 180,
          borderRadius: 999,
          backgroundColor: theme.dark ? "rgba(123,203,188,0.12)" : "rgba(20,105,94,0.12)",
        }}
      />
      <View style={{ gap: 10, maxWidth: 820 }}>
        <Text
          variant="labelLarge"
          style={{
            color: theme.colors.primary,
            textTransform: "uppercase",
            letterSpacing: 1.2,
          }}
        >
          {t("landing.finalEyebrow")}
        </Text>
        <Text variant={layout.isDesktop ? "displaySmall" : "headlineLarge"} style={{ color: theme.colors.onSurface }}>
          {t("landing.finalTitle")}
        </Text>
        <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
          {t("landing.finalBody")}
        </Text>
      </View>

      <View
        style={{
          flexDirection: layout.isDesktop ? "row" : "column",
          alignItems: layout.isDesktop ? "center" : "stretch",
          gap: 12,
        }}
      >
        <Button
          mode="contained"
          onPress={actions.onGuest}
          contentStyle={{ minHeight: 56, paddingHorizontal: 12 }}
          labelStyle={{ fontSize: 17, fontWeight: "800" }}
        >
          {t("landing.primaryCta")}
        </Button>
        <Button
          mode="contained-tonal"
          onPress={actions.onRegister}
          contentStyle={{ minHeight: 56, paddingHorizontal: 12 }}
          labelStyle={{ fontSize: 17, fontWeight: "700" }}
        >
          {t("landing.secondaryCta")}
        </Button>
      </View>
    </SurfaceCard>
  );
}

function CategoryChip({
  item,
  compact = false,
}: {
  item: CategoryItem;
  compact?: boolean;
}) {
  const theme = useTheme();

  return (
    <View
      style={{
        minWidth: compact ? 0 : 148,
        flexDirection: "row",
        alignItems: "center",
        gap: 10,
        paddingHorizontal: compact ? 14 : 16,
        paddingVertical: compact ? 12 : 14,
        borderRadius: 22,
        backgroundColor: theme.dark ? "#111313" : "#fffdfa",
        borderWidth: 1,
        borderColor: theme.colors.outlineVariant,
      }}
    >
      <View
        style={{
          width: 38,
          height: 38,
          borderRadius: 14,
          backgroundColor: theme.dark ? "rgba(123,203,188,0.12)" : "rgba(20,105,94,0.10)",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <MaterialCommunityIcons name={item.icon} size={20} color={theme.colors.primary} />
      </View>
      <Text variant="titleSmall" style={{ color: theme.colors.onSurface }}>
        {item.label}
      </Text>
    </View>
  );
}

function SectionHeading({
  eyebrow,
  title,
  subtitle,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
}) {
  const theme = useTheme();

  return (
    <View style={{ gap: 10, maxWidth: 760 }}>
      <Text
        variant="labelLarge"
        style={{
          color: theme.colors.primary,
          textTransform: "uppercase",
          letterSpacing: 1.2,
        }}
      >
        {eyebrow}
      </Text>
      <Text variant="displaySmall" style={{ color: theme.colors.onSurface }}>
        {title}
      </Text>
      <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
        {subtitle}
      </Text>
    </View>
  );
}

function BenefitCard({
  index,
  icon,
  title,
  body,
  accent = false,
  fixedHeight,
}: {
  index: string;
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  title: string;
  body: string;
  accent?: boolean;
  fixedHeight?: number;
}) {
  const theme = useTheme();

  return (
    <HoverCard style={{ flex: 1, minWidth: 0, alignSelf: "stretch" }}>
      <SurfaceCard
        tone={accent ? "accent" : "default"}
        style={{
          padding: 22,
          minHeight: fixedHeight ?? 228,
          height: fixedHeight,
          backgroundColor: accent
            ? theme.dark
              ? "#133830"
              : "#d7efe8"
            : undefined,
        }}
        contentStyle={{ gap: 14, flex: 1, justifyContent: "space-between" }}
      >
        <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
          <View
            style={{
              width: 50,
              height: 50,
              borderRadius: 18,
              alignItems: "center",
              justifyContent: "center",
              backgroundColor: accent
                ? theme.dark
                  ? "rgba(255,255,255,0.12)"
                  : "rgba(20,105,94,0.12)"
                : theme.dark
                  ? "rgba(123,203,188,0.12)"
                  : "rgba(20,105,94,0.10)",
            }}
          >
            <MaterialCommunityIcons
              name={icon}
              size={24}
              color={accent ? (theme.dark ? "#f0faf7" : theme.colors.primary) : theme.colors.primary}
            />
          </View>
          <Text
            variant="labelLarge"
            style={{
              color: accent
                ? theme.dark
                  ? "rgba(240,250,247,0.72)"
                  : theme.colors.onSurfaceVariant
                : theme.colors.onSurfaceVariant,
              letterSpacing: 1.1,
            }}
          >
            {index}
          </Text>
        </View>
        <Text
          variant="headlineSmall"
          style={{
            color: accent ? (theme.dark ? "#f0faf7" : theme.colors.onSurface) : theme.colors.onSurface,
          }}
        >
          {title}
        </Text>
        <Text
          variant="bodyLarge"
          style={{
            color: accent
              ? theme.dark
                ? "rgba(240,250,247,0.82)"
                : theme.colors.onSurfaceVariant
              : theme.colors.onSurfaceVariant,
          }}
        >
          {body}
        </Text>
      </SurfaceCard>
    </HoverCard>
  );
}

function DemoStagePreview({
  t,
  stageIndex,
  pulse,
  reduceMotion,
}: {
  t: Translator;
  stageIndex: number;
  pulse: Animated.Value;
  reduceMotion: boolean;
}) {
  const theme = useTheme();

  const shellStyle = {
    padding: 16,
    borderRadius: 24,
    borderWidth: 1,
    borderColor: theme.colors.outlineVariant,
    backgroundColor: theme.dark ? "#141616" : "#fffdfa",
    gap: 14,
  } as const;

  if (stageIndex === 0) {
    return (
      <View style={shellStyle}>
        <DemoShellHeader t={t} stageIndex={stageIndex} icon={demoStages[stageIndex].icon} />
        <View style={{ flexDirection: "row", gap: 12 }}>
          <DemoFileCard icon="file-pdf-box" title={t("landing.previewUploadPdf")} subtitle={t("landing.previewUploadPdfBody")} />
          <DemoFileCard icon="image-multiple-outline" title={t("landing.previewUploadPhotos")} subtitle={t("landing.previewUploadPhotosBody")} />
        </View>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
          <SourceChip label={t("landing.previewUploadPages")} />
          <SourceChip label={t("landing.previewUploadPdfChip")} />
          <SourceChip label={t("landing.previewUploadPhotosChip")} />
        </View>
        <DemoStatusBar label={t("landing.previewUploadReady")} tone="teal" />
      </View>
    );
  }

  if (stageIndex === 1) {
    return (
      <View style={shellStyle}>
        <DemoShellHeader t={t} stageIndex={stageIndex} icon={demoStages[stageIndex].icon} />
        <View style={{ gap: 12 }}>
          <PipelineStep label="OCR" progress={0.88} />
          <PipelineStep label="Limpieza" progress={0.74} />
          <PipelineStep label="Chunking" progress={0.64} />
          <PipelineStep label="Embeddings / RAG" progress={0.56} />
        </View>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
          <SourceChip label="OCR" />
          <SourceChip label="RAG" />
          <SourceChip label={t("landing.previewProcessingChip")} />
        </View>
      </View>
    );
  }

  if (stageIndex === 2) {
    return (
      <View style={shellStyle}>
        <DemoShellHeader t={t} stageIndex={stageIndex} icon={demoStages[stageIndex].icon} />
        <View style={{ gap: 10 }}>
          <SummaryBlock title={t("landing.previewSummaryObjective")} body={t("landing.previewSummaryObjectiveBody")} />
          <SummaryBlock title={t("landing.previewSummarySetup")} body={t("landing.previewSummarySetupBody")} />
          <SummaryBlock title={t("landing.previewSummaryTurn")} body={t("landing.previewSummaryTurnBody")} />
          <SummaryBlock title={t("landing.previewSummaryRules")} body={t("landing.previewSummaryRulesBody")} />
        </View>
        <DemoStatusBar label={t("landing.previewSummaryReady")} tone="gold" />
      </View>
    );
  }

  return (
    <View style={shellStyle}>
      <DemoShellHeader t={t} stageIndex={stageIndex} icon={demoStages[stageIndex].icon} />
      <View
        style={{
          padding: 14,
          borderRadius: 20,
          backgroundColor: theme.dark ? "rgba(123,203,188,0.08)" : "rgba(20,105,94,0.07)",
          gap: 10,
        }}
      >
        <Text variant="labelLarge" style={{ color: theme.colors.primary }}>
          {t("landing.answerQuestion")}
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurface }}>
          {t("landing.answerBody")}
        </Text>
      </View>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
        <SourceChip label={t("landing.answerSource1")} />
        <SourceChip label={t("landing.answerSource2")} />
        <Animated.View style={reduceMotion ? undefined : { transform: [{ scale: pulse }] }}>
          <View
            style={{
              width: 38,
              height: 38,
              borderRadius: 14,
              alignItems: "center",
              justifyContent: "center",
              backgroundColor: theme.dark ? "rgba(123,203,188,0.14)" : "rgba(20,105,94,0.12)",
            }}
          >
            <MaterialCommunityIcons name="volume-high" size={18} color={theme.colors.primary} />
          </View>
        </Animated.View>
      </View>
      <DemoStatusBar label={t("landing.previewAnswerReady")} tone="teal" />
    </View>
  );
}

function DemoShellHeader({
  t,
  stageIndex,
  icon,
}: {
  t: Translator;
  stageIndex: number;
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
}) {
  const theme = useTheme();

  return (
    <View
      style={{
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 12,
      }}
    >
      <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
        <View
          style={{
            width: 42,
            height: 42,
            borderRadius: 15,
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: theme.dark ? "rgba(123,203,188,0.12)" : "rgba(20,105,94,0.10)",
          }}
        >
          <MaterialCommunityIcons name={icon} size={22} color={theme.colors.primary} />
        </View>
        <View style={{ gap: 2 }}>
          <Text variant="titleMedium" style={{ color: theme.colors.onSurface }}>
            {t("landing.mockupPanelTitle")}
          </Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            {t("landing.mockupPanelSubtitle")}
          </Text>
        </View>
      </View>
      <View
        style={{
          paddingHorizontal: 10,
          paddingVertical: 6,
          borderRadius: 999,
          backgroundColor: theme.dark ? "rgba(255,255,255,0.06)" : "rgba(18,17,17,0.06)",
        }}
      >
        <Text variant="labelMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          0{stageIndex + 1}/04
        </Text>
      </View>
    </View>
  );
}

function DemoFileCard({
  icon,
  title,
  subtitle,
}: {
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  title: string;
  subtitle: string;
}) {
  const theme = useTheme();

  return (
    <View
      style={{
        flex: 1,
        minWidth: 0,
        padding: 14,
        borderRadius: 20,
        backgroundColor: theme.dark ? "#111313" : "#f8f3ec",
        gap: 8,
      }}
    >
      <MaterialCommunityIcons name={icon} size={22} color={theme.colors.primary} />
      <Text variant="titleSmall" style={{ color: theme.colors.onSurface }}>
        {title}
      </Text>
      <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
        {subtitle}
      </Text>
    </View>
  );
}

function PipelineStep({ label, progress }: { label: string; progress: number }) {
  const theme = useTheme();

  return (
    <View style={{ gap: 6 }}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 10 }}>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurface }}>
          {label}
        </Text>
        <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
          {Math.round(progress * 100)}%
        </Text>
      </View>
      <View
        style={{
          height: 8,
          borderRadius: 999,
          overflow: "hidden",
          backgroundColor: theme.dark ? "rgba(255,255,255,0.06)" : "rgba(18,17,17,0.06)",
        }}
      >
        <View
          style={{
            width: `${Math.round(progress * 100)}%`,
            height: "100%",
            borderRadius: 999,
            backgroundColor: theme.colors.primary,
          }}
        />
      </View>
    </View>
  );
}

function SummaryBlock({ title, body }: { title: string; body: string }) {
  const theme = useTheme();

  return (
    <View
      style={{
        padding: 12,
        borderRadius: 18,
        backgroundColor: theme.dark ? "#111313" : "#f8f3ec",
        gap: 4,
      }}
    >
      <Text variant="labelLarge" style={{ color: theme.colors.primary }}>
        {title}
      </Text>
      <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
        {body}
      </Text>
    </View>
  );
}

function DemoStatusBar({
  label,
  tone,
}: {
  label: string;
  tone: "teal" | "gold";
}) {
  const theme = useTheme();
  const backgroundColor =
    tone === "teal"
      ? theme.dark
        ? "rgba(123,203,188,0.10)"
        : "rgba(20,105,94,0.10)"
      : theme.dark
        ? "rgba(221,181,139,0.12)"
        : "rgba(216,163,109,0.14)";

  const color = tone === "teal" ? theme.colors.primary : theme.colors.secondary;

  return (
    <View
      style={{
        paddingHorizontal: 12,
        paddingVertical: 10,
        borderRadius: 18,
        backgroundColor,
      }}
    >
      <Text variant="labelLarge" style={{ color }}>
        {label}
      </Text>
    </View>
  );
}

function DemoLine({
  active,
  icon,
  text,
}: {
  active: boolean;
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  text: string;
}) {
  const theme = useTheme();

  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
      <View
        style={{
          width: 34,
          height: 34,
          borderRadius: 12,
          alignItems: "center",
          justifyContent: "center",
          backgroundColor: active
            ? theme.dark
              ? "rgba(123,203,188,0.12)"
              : "rgba(20,105,94,0.10)"
            : theme.dark
              ? "rgba(255,255,255,0.05)"
              : "rgba(18,17,17,0.05)",
        }}
      >
        <MaterialCommunityIcons
          name={icon}
          size={18}
          color={active ? theme.colors.primary : theme.colors.onSurfaceVariant}
        />
      </View>
      <Text
        variant="bodyMedium"
        style={{
          flex: 1,
          color: active ? theme.colors.onSurface : theme.colors.onSurfaceVariant,
        }}
      >
        {text}
      </Text>
    </View>
  );
}

function SourceChip({ label }: { label: string }) {
  const theme = useTheme();

  return (
    <View
      style={{
        paddingHorizontal: 12,
        paddingVertical: 7,
        borderRadius: 999,
        backgroundColor: theme.dark ? "rgba(255,255,255,0.06)" : "rgba(18,17,17,0.06)",
      }}
    >
      <Text variant="labelMedium" style={{ color: theme.colors.onSurfaceVariant }}>
        {label}
      </Text>
    </View>
  );
}

function HoverCard({
  children,
  style,
}: {
  children: ReactNode;
  style?: object;
}) {
  const theme = useTheme();

  return (
    <Pressable
      style={({ hovered }) => [
        style,
        hovered && Platform.OS === "web"
          ? {
              transform: [{ translateY: -4 }],
            }
          : null,
      ]}
    >
      {({ hovered }) => (
        <View
          style={{
            borderRadius: 26,
            shadowColor: hovered && Platform.OS === "web" ? theme.colors.primary : "#000000",
            shadowOpacity: hovered && Platform.OS === "web" ? 0.16 : 0.04,
            shadowRadius: hovered && Platform.OS === "web" ? 22 : 14,
            shadowOffset: { width: 0, height: hovered && Platform.OS === "web" ? 14 : 8 },
          }}
        >
          {children}
        </View>
      )}
    </Pressable>
  );
}

function useReducedMotion() {
  const [reduceMotion, setReduceMotion] = useState(false);

  useEffect(() => {
    let mounted = true;

    AccessibilityInfo.isReduceMotionEnabled()
      .then((value) => {
        if (mounted) {
          setReduceMotion(value);
        }
      })
      .catch(() => undefined);

    const subscription = AccessibilityInfo.addEventListener?.(
      "reduceMotionChanged",
      setReduceMotion,
    );

    return () => {
      mounted = false;
      subscription?.remove?.();
    };
  }, []);

  return reduceMotion;
}
