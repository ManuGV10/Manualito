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

function buildRegisterSchema(
  t: (key: Parameters<typeof import("@/shared/i18n").translate>[1]) => string,
) {
  return z
    .object({
      email: z.string().trim().email(t("auth.register.emailError")),
      password: z.string().min(8, t("auth.register.passwordError")),
      confirmPassword: z.string().min(8, t("auth.register.confirmPasswordError")),
    })
    .refine((value) => value.password === value.confirmPassword, {
      path: ["confirmPassword"],
      message: t("auth.register.passwordMismatch"),
    });
}

type RegisterFormValues = z.infer<ReturnType<typeof buildRegisterSchema>>;

export function RegisterScreen() {
  const setAuthenticatedSession = useSessionStore((state) => state.setAuthenticatedSession);
  const mode = useSessionStore((state) => state.mode);
  const theme = useTheme();
  const isWeb = Platform.OS === "web";
  const insets = useSafeAreaInsets();
  const { t } = useI18n();
  const registerSchema = buildRegisterSchema(t);
  const {
    control,
    handleSubmit,
    clearErrors,
    setError,
    formState: { errors, isValid },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      email: "",
      password: "",
      confirmPassword: "",
    },
    mode: "onChange",
  });

  const registerMutation = useMutation({
    mutationFn: ({ email, password }: RegisterFormValues) => authApi.register({ email, password }),
    onSuccess: async (result) => {
      await setAuthenticatedSession(result.access_token, result.user);
      queryClient.clear();
      router.replace("/(app)/(tabs)/library");
    },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      await registerMutation.mutateAsync(values);
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setError("email", {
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
            <Text variant="displaySmall">{t("auth.register.title")}</Text>
            <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
              {t("auth.register.subtitle")}
            </Text>
          </View>
          <RegisterForm
            control={control}
            errors={errors}
            clearErrors={clearErrors}
            onSubmit={() => void onSubmit()}
            isValid={isValid}
            isPending={registerMutation.isPending}
            submitLabel={t("auth.register.submit")}
            secondaryLabel={t("auth.register.haveAccount")}
            onSecondary={() => router.push("/(auth)/login")}
          />
          {registerMutation.isError ? (
            <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
              {registerMutation.error instanceof Error
                ? registerMutation.error.message
                : t("auth.register.error")}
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
          backgroundColor: theme.colors.surfaceVariant,
          paddingHorizontal: 56,
          paddingVertical: 48,
          justifyContent: "center",
          gap: 24,
        }}
      >
        <AppLogo />
        <Text variant="displayLarge" style={{ color: theme.colors.onSurface, maxWidth: 540 }}>
          {t("auth.register.title")}
        </Text>
        <Text variant="headlineSmall" style={{ color: theme.colors.onSurfaceVariant, maxWidth: 540 }}>
          {t("auth.register.subtitle")}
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
            <Text variant="headlineLarge">{t("auth.register.submit")}</Text>
            <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
              {t("auth.register.subtitle")}
            </Text>
          </View>

          <SurfaceCard style={{ padding: 28 }}>
            <RegisterForm
              control={control}
              errors={errors}
              clearErrors={clearErrors}
              onSubmit={() => void onSubmit()}
              isValid={isValid}
              isPending={registerMutation.isPending}
              submitLabel={t("auth.register.submit")}
              secondaryLabel={t("auth.register.haveAccount")}
              onSecondary={() => router.push("/(auth)/login")}
            />
            {registerMutation.isError ? (
              <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                {registerMutation.error instanceof Error
                  ? registerMutation.error.message
                  : t("auth.register.error")}
              </Text>
            ) : null}
          </SurfaceCard>
        </View>
      </View>
    </View>
  );
}

function RegisterForm({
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
  control: ReturnType<typeof useForm<RegisterFormValues>>["control"];
  errors: ReturnType<typeof useForm<RegisterFormValues>>["formState"]["errors"];
  clearErrors: ReturnType<typeof useForm<RegisterFormValues>>["clearErrors"];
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
            label={t("auth.register.email")}
            autoCapitalize="none"
            keyboardType="email-address"
            value={value}
            onChangeText={(nextValue) => {
              clearErrors("email");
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
            label={t("auth.register.password")}
            secureTextEntry
            value={value}
            onChangeText={(nextValue) => {
              clearErrors(["password", "confirmPassword"]);
              onChange(nextValue);
            }}
            error={Boolean(errors.password)}
            left={<TextInput.Icon icon={() => <MaterialCommunityIcons name="lock-outline" size={20} />} />}
          />
        )}
      />
      {errors.password ? <Text variant="bodySmall">{errors.password.message}</Text> : null}

      <Controller
        control={control}
        name="confirmPassword"
        render={({ field: { onChange, value } }) => (
          <TextInput
            mode="outlined"
            label={t("auth.register.confirmPassword")}
            secureTextEntry
            value={value}
            onChangeText={(nextValue) => {
              clearErrors("confirmPassword");
              onChange(nextValue);
            }}
            error={Boolean(errors.confirmPassword)}
            left={<TextInput.Icon icon={() => <MaterialCommunityIcons name="shield-check-outline" size={20} />} />}
          />
        )}
      />
      {errors.confirmPassword ? <Text variant="bodySmall">{errors.confirmPassword.message}</Text> : null}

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
