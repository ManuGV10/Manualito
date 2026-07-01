import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Redirect, router } from "expo-router";
import { Platform, ScrollView, View } from "react-native";
import { useMutation } from "@tanstack/react-query";
import { Button, Text, TextInput, useTheme } from "react-native-paper";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import { authApi } from "@/features/auth/api/auth.api";
import { ApiError } from "@/shared/api/client";
import { AppLogo } from "@/shared/components/AppLogo";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useI18n } from "@/shared/i18n";
import { queryClient } from "@/shared/query/client";
import { useSessionStore } from "@/shared/store/session.store";

function buildLoginSchema(
  t: (key: Parameters<typeof import("@/shared/i18n").translate>[1]) => string,
) {
  return z.object({
    email: z.string().trim().email(t("auth.login.emailError")),
    password: z.string().min(8, t("auth.login.passwordError")),
  });
}

type LoginFormValues = z.infer<ReturnType<typeof buildLoginSchema>>;

export function LoginScreen() {
  const setAuthenticatedSession = useSessionStore((state) => state.setAuthenticatedSession);
  const mode = useSessionStore((state) => state.mode);
  const theme = useTheme();
  const isWeb = Platform.OS === "web";
  const insets = useSafeAreaInsets();
  const { t } = useI18n();
  const loginSchema = buildLoginSchema(t);
  const {
    control,
    handleSubmit,
    clearErrors,
    setError,
    formState: { errors, isValid },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
    },
    mode: "onChange",
  });

  const loginMutation = useMutation({
    mutationFn: authApi.login,
    onSuccess: async (result) => {
      await setAuthenticatedSession(result.access_token, result.user);
      queryClient.clear();
      router.replace("/(app)/(tabs)/library");
    },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      await loginMutation.mutateAsync(values);
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 404)) {
        setError("password", {
          type: "server",
          message: error.detail,
        });
      }
    }
  });

  if (mode === "authenticated") {
    return <Redirect href="/(app)/(tabs)/library" />;
  }

  if (!isWeb) {
    return (
      <ScrollView
        contentContainerStyle={{
          paddingHorizontal: 20,
          paddingTop: Math.max(insets.top, 24),
          paddingBottom: Math.max(insets.bottom + 24, 24),
          gap: 20,
          alignItems: "center",
          backgroundColor: theme.colors.background,
          minHeight: "100%",
        }}
      >
        <View style={{ width: "100%", maxWidth: 420, gap: 20 }}>
          <AppLogo compact />
          <View style={{ gap: 8 }}>
            <Text variant="displaySmall">{t("auth.login.title")}</Text>
            <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
              {t("auth.login.subtitle")}
            </Text>
          </View>
          <LoginForm
            control={control}
            errors={errors}
            clearErrors={clearErrors}
            onSubmit={() => void onSubmit()}
            isValid={isValid}
            isPending={loginMutation.isPending}
            submitLabel={t("auth.login.submit")}
            secondaryLabel={t("auth.login.createAccount")}
            onSecondary={() => router.push("/(auth)/register")}
          />
          {loginMutation.isError ? (
            <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
              {loginMutation.error instanceof Error
                ? loginMutation.error.message
                : t("auth.login.error")}
            </Text>
          ) : null}
        </View>
      </ScrollView>
    );
  }

  return (
    <View style={{ flex: 1, flexDirection: "row", backgroundColor: theme.colors.background }}>
      <View
        style={{
          flex: 1,
          backgroundColor: theme.colors.primary,
          paddingHorizontal: 52,
          paddingVertical: 48,
          justifyContent: "center",
          gap: 24,
        }}
      >
        <AppLogo
          textColor={theme.colors.onPrimary}
          iconBackgroundColor="rgba(255,255,255,0.16)"
          iconColor={theme.colors.onPrimary}
        />
        <Text variant="displayLarge" style={{ color: theme.colors.onPrimary, maxWidth: 520 }}>
          {t("auth.login.title")}
        </Text>
        <Text
          variant="headlineSmall"
          style={{ color: theme.colors.onPrimary, opacity: 0.88, maxWidth: 520 }}
        >
          {t("auth.login.subtitle")}
        </Text>
      </View>

      <View
        style={{
          flex: 1,
          paddingHorizontal: 72,
          paddingVertical: 48,
          justifyContent: "center",
        }}
      >
        <View style={{ maxWidth: 520, width: "100%", gap: 18 }}>
          <AppLogo compact />
          <View style={{ gap: 8 }}>
            <Text variant="headlineLarge">{t("auth.login.submit")}</Text>
            <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
              {t("auth.login.subtitle")}
            </Text>
          </View>

          <SurfaceCard style={{ padding: 28 }}>
            <LoginForm
              control={control}
              errors={errors}
              clearErrors={clearErrors}
              onSubmit={() => void onSubmit()}
              isValid={isValid}
              isPending={loginMutation.isPending}
              submitLabel={t("auth.login.submit")}
              secondaryLabel={t("auth.login.createAccount")}
              onSecondary={() => router.push("/(auth)/register")}
            />
            {loginMutation.isError ? (
              <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                {loginMutation.error instanceof Error
                  ? loginMutation.error.message
                  : t("auth.login.error")}
              </Text>
            ) : null}
          </SurfaceCard>
        </View>
      </View>
    </View>
  );
}

function LoginForm({
  control,
  errors,
  clearErrors,
  onSubmit,
  isValid,
  isPending,
  submitLabel,
  secondaryLabel,
  onSecondary,
}: {
  control: ReturnType<typeof useForm<LoginFormValues>>["control"];
  errors: ReturnType<typeof useForm<LoginFormValues>>["formState"]["errors"];
  clearErrors: ReturnType<typeof useForm<LoginFormValues>>["clearErrors"];
  onSubmit: () => void;
  isValid: boolean;
  isPending: boolean;
  submitLabel: string;
  secondaryLabel: string;
  onSecondary: () => void;
}) {
  const { t } = useI18n();

  return (
    <View style={{ gap: 16 }}>
      <Controller
        control={control}
        name="email"
        render={({ field: { onChange, value } }) => (
          <TextInput
            mode="outlined"
            label={t("auth.login.email")}
            autoCapitalize="none"
            keyboardType="email-address"
            value={value}
            onChangeText={(nextValue) => {
              clearErrors(["email", "password"]);
              onChange(nextValue);
            }}
            error={Boolean(errors.email)}
            left={<TextInput.Icon icon={() => <MaterialCommunityIcons name="email-outline" size={20} />} />}
          />
        )}
      />
      {errors.email ? <Text variant="bodySmall">{errors.email.message}</Text> : null}

      <Controller
        control={control}
        name="password"
        render={({ field: { onChange, value } }) => (
          <TextInput
            mode="outlined"
            label={t("auth.login.password")}
            secureTextEntry
            value={value}
            onChangeText={(nextValue) => {
              clearErrors("password");
              onChange(nextValue);
            }}
            error={Boolean(errors.password)}
            left={<TextInput.Icon icon={() => <MaterialCommunityIcons name="lock-outline" size={20} />} />}
          />
        )}
      />
      {errors.password ? <Text variant="bodySmall">{errors.password.message}</Text> : null}

      <Button
        mode="contained"
        onPress={onSubmit}
        disabled={!isValid || isPending}
        loading={isPending}
      >
        {submitLabel}
      </Button>

      <Button mode="text" onPress={onSecondary}>
        {secondaryLabel}
      </Button>
    </View>
  );
}
