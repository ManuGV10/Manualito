import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Image, Platform, Pressable, ScrollView, useWindowDimensions, View } from "react-native";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import { Button, HelperText, Text, TextInput, useTheme } from "react-native-paper";
import { router } from "expo-router";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { AppShell } from "@/shared/components/AppShell";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useI18n } from "@/shared/i18n";
import { queryKeys } from "@/shared/query/keys";
import { useSessionStore } from "@/shared/store/session.store";

type UploadSelectionFile = {
  uri: string;
  name: string;
  type: string;
  file?: File | null;
  previewUri: string;
  isObjectUrl: boolean;
};

type UploadKind = "pdf" | "images";

export function UploadScreen() {
  const { width } = useWindowDimensions();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState("");
  const [selectedKind, setSelectedKind] = useState<UploadKind>("pdf");
  const [selectedFiles, setSelectedFiles] = useState<UploadSelectionFile[]>([]);
  const [localError, setLocalError] = useState<string | null>(null);
  const [isDraggingOver, setIsDraggingOver] = useState(false);
  const theme = useTheme();
  const mode = useSessionStore((state) => state.mode);
  const refreshGuestSession = useSessionStore((state) => state.refreshGuestSession);
  const { t } = useI18n();
  const isWeb = Platform.OS === "web";
  const isDesktopWeb = isWeb && width >= 960;

  const processManualMutation = useMutation({
    mutationFn: async () => {
      const manual = await manualsApi.create(title.trim());

      try {
        if (selectedKind === "pdf") {
          await manualsApi.uploadPdf(manual.id, selectedFiles[0]);
        } else {
          await manualsApi.uploadImages(manual.id, selectedFiles);
        }
      } catch (error) {
        await cleanupManualAfterFailedUpload(manual.id, queryClient);
        throw error;
      }

      return manualsApi.process(manual.id);
    },
    onSuccess: async (manual) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.manuals });
      if (mode === "guest") {
        await refreshGuestSession();
      }
      router.push(`/(app)/manuals/${manual.id}`);
    },
    onError: async () => {
      if (mode === "guest") {
        await refreshGuestSession();
      }
    },
  });

  useEffect(() => {
    return () => {
      revokePreviewUrls(selectedFiles);
    };
  }, [selectedFiles]);

  const helperText = mode === "guest" ? t("upload.helperGuest") : t("upload.helperAuth");
  const uploadError =
    processManualMutation.error instanceof Error
      ? processManualMutation.error.message
      : t("upload.fileError");
  const canProcess =
    title.trim().length > 0 && selectedFiles.length > 0 && !processManualMutation.isPending;
  const previewCountLabel = useMemo(() => {
    if (selectedFiles.length === 0) {
      return t("upload.previewEmpty");
    }

    return t("upload.previewSelected", { count: selectedFiles.length });
  }, [selectedFiles.length, t]);

  const applySelection = (kind: UploadKind, nextFiles: UploadSelectionFile[]) => {
    revokePreviewUrls(selectedFiles);
    setSelectedKind(kind);
    setSelectedFiles(nextFiles);
    setLocalError(null);
  };

  const handlePickPdf = async () => {
    const result = await DocumentPicker.getDocumentAsync({
      type: ["application/pdf"],
      multiple: false,
      copyToCacheDirectory: true,
    });

    if (result.canceled || !result.assets?.length) {
      return;
    }

    const asset = result.assets[0];
    const file = await createSelectionFile({
      uri: asset.uri,
      name: asset.name,
      type: asset.mimeType ?? "application/pdf",
      file: "file" in asset ? asset.file ?? null : null,
    });

    applySelection("pdf", [file]);
  };

  const handlePickImages = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) {
      setLocalError(t("upload.galleryPermission"));
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsMultipleSelection: true,
      quality: 1,
      selectionLimit: 10,
    });

    if (result.canceled || !result.assets?.length) {
      return;
    }

    const nextFiles = await Promise.all(
      result.assets.map((asset, index) =>
        createSelectionFile({
          uri: asset.uri,
          name: asset.fileName ?? `page_${index + 1}.jpg`,
          type: asset.mimeType ?? "image/jpeg",
          file: "file" in asset ? asset.file ?? null : null,
        }),
      ),
    );

    applySelection("images", nextFiles);
  };

  const handleSelectFiles = async () => {
    if (selectedKind === "pdf") {
      await handlePickPdf();
      return;
    }

    await handlePickImages();
  };

  const handleDropFiles = async (fileList: FileList | null) => {
    if (!fileList?.length) {
      return;
    }

    const droppedFiles = Array.from(fileList);

    if (selectedKind === "pdf") {
      const pdfFile = droppedFiles.find(
        (file) => file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf"),
      );

      if (!pdfFile) {
        setLocalError(t("upload.dropPdfOnly"));
        return;
      }

      const nextFile = await createSelectionFile({
        uri: URL.createObjectURL(pdfFile),
        name: pdfFile.name,
        type: pdfFile.type || "application/pdf",
        file: pdfFile,
      });

      applySelection("pdf", [nextFile]);
      return;
    }

    const imageFiles = droppedFiles.filter((file) => file.type.startsWith("image/"));
    if (!imageFiles.length) {
      setLocalError(t("upload.dropImagesOnly"));
      return;
    }

    const nextFiles = await Promise.all(
      imageFiles.map((file) =>
        createSelectionFile({
          uri: URL.createObjectURL(file),
          name: file.name,
          type: file.type || "image/jpeg",
          file,
        }),
      ),
    );

    applySelection("images", nextFiles);
  };

  const renderMobilePreview = () => {
    if (!selectedFiles.length) {
      return (
        <View
          style={{
            minHeight: 320,
            borderRadius: 24,
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            backgroundColor: theme.colors.elevation.level1,
            padding: 24,
          }}
        >
          <MaterialCommunityIcons
            name={selectedKind === "pdf" ? "file-document-outline" : "image-outline"}
            size={40}
            color={theme.colors.onSurfaceVariant}
          />
          <Text variant="titleMedium">{t("upload.previewTitle")}</Text>
          <Text
            variant="bodyMedium"
            style={{ color: theme.colors.onSurfaceVariant, textAlign: "center" }}
          >
            {t("upload.previewEmpty")}
          </Text>
        </View>
      );
    }

    if (selectedKind === "pdf") {
      const previewFile = selectedFiles[0];

      if (isWeb) {
        return (
          <View
            style={{
              minHeight: 360,
              borderRadius: 24,
              overflow: "hidden",
              backgroundColor: theme.colors.elevation.level1,
              gap: 10,
              padding: 14,
            }}
          >
            <Text variant="titleSmall" numberOfLines={1}>
              {previewFile.name}
            </Text>
            <View
              style={{
                flex: 1,
                minHeight: 0,
                borderRadius: 18,
                overflow: "hidden",
                backgroundColor: theme.colors.surfaceVariant,
              }}
            >
              <iframe
                src={previewFile.previewUri}
                title={previewFile.name}
                style={{ width: "100%", height: "100%", border: "none", display: "block" }}
              />
            </View>
          </View>
        );
      }

      return (
        <View
          style={{
            minHeight: 320,
            borderRadius: 24,
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            backgroundColor: theme.colors.elevation.level1,
            padding: 24,
          }}
        >
          <MaterialCommunityIcons name="file-pdf-box" size={46} color={theme.colors.primary} />
          <Text variant="titleMedium">{previewFile.name}</Text>
          <Text
            variant="bodyMedium"
            style={{ color: theme.colors.onSurfaceVariant, textAlign: "center" }}
          >
            {t("upload.previewPdfHint")}
          </Text>
        </View>
      );
    }

    return (
      <ScrollView style={{ maxHeight: 460 }} contentContainerStyle={{ gap: 14 }}>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 14 }}>
          {selectedFiles.map((file) => (
            <View
              key={file.name + file.previewUri}
              style={{
                width: "47%",
                gap: 8,
              }}
            >
              <Image
                source={{ uri: file.previewUri }}
                style={{
                  width: "100%",
                  aspectRatio: 0.78,
                  borderRadius: 18,
                  backgroundColor: theme.colors.elevation.level1,
                }}
                resizeMode="cover"
              />
              <Text variant="bodySmall" numberOfLines={2}>
                {file.name}
              </Text>
            </View>
          ))}
        </View>
      </ScrollView>
    );
  };

  const renderWebPreview = (): ReactNode => {
    if (!selectedFiles.length) {
      return (
        <View
          style={{
            flex: 1,
            minHeight: 0,
            borderRadius: 24,
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            backgroundColor: theme.colors.elevation.level1,
            padding: 24,
          }}
        >
          <MaterialCommunityIcons
            name={selectedKind === "pdf" ? "file-document-outline" : "image-outline"}
            size={40}
            color={theme.colors.onSurfaceVariant}
          />
          <Text variant="titleMedium">{t("upload.previewTitle")}</Text>
          <Text
            variant="bodyMedium"
            style={{ color: theme.colors.onSurfaceVariant, textAlign: "center" }}
          >
            {t("upload.previewEmpty")}
          </Text>
        </View>
      );
    }

    if (selectedKind === "pdf") {
      const previewFile = selectedFiles[0];

      return (
        <View style={{ flex: 1, minHeight: 0, gap: 12 }}>
          <Text variant="titleSmall" numberOfLines={1}>
            {previewFile.name}
          </Text>
          <View
            style={{
              flex: 1,
              minHeight: 0,
              height: "100%",
              borderRadius: 20,
              overflow: "hidden",
              backgroundColor: theme.colors.elevation.level1,
            }}
          >
            <iframe
              src={previewFile.previewUri}
              title={previewFile.name}
              style={{ width: "100%", height: "100%", border: "none", display: "block" }}
            />
          </View>
        </View>
      );
    }

    const { columns, rows } = getWebImageGridLayout(selectedFiles.length);

    return (
      <View
        style={{
          flex: 1,
          minHeight: 0,
          display: "grid" as never,
          gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` as never,
          gridTemplateRows: `repeat(${rows}, minmax(0, 1fr))` as never,
          gap: 14,
        }}
      >
        {selectedFiles.map((file) => (
          <View
            key={file.name + file.previewUri}
            style={{
              minWidth: 0,
              minHeight: 0,
              overflow: "hidden",
              borderRadius: 18,
              backgroundColor: theme.colors.elevation.level1,
              position: "relative",
            }}
          >
            <Image
              source={{ uri: file.previewUri }}
              style={{
                width: "100%",
                height: "100%",
                backgroundColor: theme.colors.elevation.level1,
              }}
              resizeMode="contain"
            />
            <View
              style={{
                position: "absolute",
                left: 8,
                right: 8,
                bottom: 8,
                borderRadius: 10,
                paddingHorizontal: 8,
                paddingVertical: 4,
                backgroundColor: "rgba(0,0,0,0.58)",
              }}
            >
              <Text
                variant="bodySmall"
                numberOfLines={1}
                style={{ color: "#fff" }}
              >
                {file.name}
              </Text>
            </View>
          </View>
        ))}
      </View>
    );
  };

  const renderPreview = () => (isDesktopWeb ? renderWebPreview() : renderMobilePreview());

  if (!isDesktopWeb) {
    return (
      <AppShell navKey="upload" title={t("upload.title")} subtitle={t("upload.subtitle")}>
        <View style={{ gap: 18 }}>
          <SurfaceCard>
            <View style={{ gap: 16 }}>
              <Text variant="titleMedium">{t("upload.section")}</Text>
              <TextInput
                mode="outlined"
                label={t("upload.fieldTitle")}
                placeholder={t("upload.placeholder")}
                value={title}
                onChangeText={setTitle}
              />
              <View style={{ flexDirection: "row", gap: 8, flexWrap: "wrap" }}>
                <FormatOption
                  icon="file-pdf-box"
                  label={t("upload.formatPdf")}
                  selected={selectedKind === "pdf"}
                  onPress={() => {
                    setSelectedKind("pdf");
                    applySelection("pdf", []);
                  }}
                />
                <FormatOption
                  icon="image-multiple-outline"
                  label={t("upload.formatImages")}
                  selected={selectedKind === "images"}
                  onPress={() => {
                    setSelectedKind("images");
                    applySelection("images", []);
                  }}
                />
              </View>
              <Button mode="outlined" onPress={() => void handleSelectFiles()}>
                {selectedKind === "pdf" ? t("upload.pickPdfLocal") : t("upload.pickImagesLocal")}
              </Button>
              <HelperText type="info">{helperText}</HelperText>
              <Text variant="bodySmall">{previewCountLabel}</Text>
              {renderPreview()}
              <Button
                mode="contained"
                onPress={() => {
                  void processManualMutation.mutateAsync().catch(() => undefined);
                }}
                disabled={!canProcess}
                loading={processManualMutation.isPending}
              >
                {t("upload.processManual")}
              </Button>
              {processManualMutation.isError ? (
                <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                  {uploadError}
                </Text>
              ) : null}
              {localError ? (
                <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                  {localError}
                </Text>
              ) : null}
            </View>
          </SurfaceCard>
        </View>
      </AppShell>
    );
  }

  return (
    <AppShell navKey="upload" title={t("upload.title")} subtitle={t("upload.subtitle")} withSearch>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr)",
          alignItems: "stretch",
          gap: 24,
        }}
      >
        <div style={{ minWidth: 0, display: "flex" }}>
          <SurfaceCard
            style={{ padding: 28, width: "100%", height: "100%" }}
            contentStyle={{ flex: 1 }}
          >
            <View style={{ gap: 22 }}>
              <Text variant="headlineSmall">{t("upload.section")}</Text>
              <TextInput
                mode="outlined"
                label={t("upload.fieldTitle")}
                placeholder={t("upload.placeholder")}
                value={title}
                onChangeText={setTitle}
              />

              <View style={{ gap: 10 }}>
                <Text variant="labelMedium">{t("upload.format")}</Text>
                <View
                  style={{
                    flexDirection: "row",
                    alignItems: "center",
                    alignSelf: "flex-start",
                    gap: 8,
                    padding: 6,
                    borderRadius: 18,
                    backgroundColor: theme.colors.elevation.level2,
                  }}
                >
                  <FormatOption
                    icon="file-pdf-box"
                    label={t("upload.formatPdf")}
                    selected={selectedKind === "pdf"}
                    onPress={() => applySelection("pdf", [])}
                  />
                  <FormatOption
                    icon="image-multiple-outline"
                    label={t("upload.formatImages")}
                    selected={selectedKind === "images"}
                    onPress={() => applySelection("images", [])}
                  />
                </View>
              </View>

              <View style={{ gap: 10 }}>
                <Text variant="labelMedium">{t("upload.sourceFiles")}</Text>
                <div
                  onDragOver={(event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    if (event.dataTransfer) {
                      event.dataTransfer.dropEffect = "copy";
                    }
                    setIsDraggingOver(true);
                  }}
                  onDragEnter={(event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    setIsDraggingOver(true);
                  }}
                  onDragLeave={(event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    setIsDraggingOver(false);
                  }}
                  onDrop={(event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    setIsDraggingOver(false);
                    void handleDropFiles(event.dataTransfer?.files ?? null);
                  }}
                  style={{
                    borderRadius: 28,
                    borderWidth: 2,
                    borderStyle: "dashed",
                    borderColor: isDraggingOver ? theme.colors.primary : theme.colors.outline,
                    padding: "34px 26px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    backgroundColor: isDraggingOver
                      ? theme.colors.primaryContainer
                      : theme.colors.elevation.level1,
                  }}
                >
                  <View style={{ gap: 14, alignItems: "center", maxWidth: 420 }}>
                    <View
                      style={{
                        width: 72,
                        height: 72,
                        borderRadius: 36,
                        alignItems: "center",
                        justifyContent: "center",
                        backgroundColor: theme.colors.surface,
                      }}
                    >
                      <MaterialCommunityIcons
                        name="cloud-upload-outline"
                        size={34}
                        color={theme.colors.primary}
                      />
                    </View>
                    <Text variant="titleLarge">
                      {selectedKind === "pdf"
                        ? t("upload.sourceTitlePdf")
                        : t("upload.sourceTitleImages")}
                    </Text>
                    <Text
                      variant="bodyMedium"
                      style={{ color: theme.colors.onSurfaceVariant, textAlign: "center" }}
                    >
                      {selectedKind === "pdf"
                        ? t("upload.sourceSubtitlePdf")
                        : t("upload.sourceSubtitleImages")}
                    </Text>
                    <Button mode="contained-tonal" onPress={() => void handleSelectFiles()}>
                      {selectedKind === "pdf"
                        ? t("upload.pickPdfLocal")
                        : t("upload.pickImagesLocal")}
                    </Button>
                  </View>
                </div>
              </View>

              <HelperText type="info">{helperText}</HelperText>

              <SurfaceCard tone="muted">
                <View style={{ gap: 10 }}>
                  <Text variant="titleMedium">{t("upload.process")}</Text>
                  <Text variant="bodyMedium">{previewCountLabel}</Text>
                  <Button
                    mode="contained"
                    onPress={() => {
                      void processManualMutation.mutateAsync().catch(() => undefined);
                    }}
                    disabled={!canProcess}
                    loading={processManualMutation.isPending}
                  >
                    {t("upload.processManual")}
                  </Button>
                </View>
              </SurfaceCard>

              {processManualMutation.isError ? (
                <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                  {uploadError}
                </Text>
              ) : null}
              {localError ? (
                <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                  {localError}
                </Text>
              ) : null}
            </View>
          </SurfaceCard>
        </div>

        <div style={{ minWidth: 0, display: "flex" }}>
          <SurfaceCard
            padded={false}
            style={{ overflow: "hidden", width: "100%", height: "100%" }}
            contentStyle={{ flex: 1, minHeight: 0, gap: 0 }}
          >
            <View
              style={{
                flex: 1,
                minHeight: 0,
                backgroundColor: theme.colors.surfaceVariant,
                padding: 24,
                gap: 14,
              }}
            >
              <View style={{ gap: 8 }}>
                <Text variant="titleMedium">{t("upload.previewTitle")}</Text>
                <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
                  {previewCountLabel}
                </Text>
              </View>
              <View style={{ flex: 1, minHeight: 0 }}>{renderPreview()}</View>
            </View>
          </SurfaceCard>
        </div>
      </div>
    </AppShell>
  );
}

function FormatOption({
  icon,
  label,
  selected,
  onPress,
}: {
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  label: string;
  selected: boolean;
  onPress: () => void;
}) {
  const theme = useTheme();

  return (
    <Pressable
      onPress={onPress}
      style={{
        flexDirection: "row",
        alignItems: "center",
        gap: 10,
        borderRadius: 14,
        paddingHorizontal: 18,
        paddingVertical: 12,
        backgroundColor: selected ? theme.colors.elevation.level1 : "transparent",
      }}
    >
      <MaterialCommunityIcons
        name={icon}
        size={20}
        color={selected ? theme.colors.primary : theme.colors.onSurfaceVariant}
      />
      <Text
        variant="titleSmall"
        style={{
          color: selected ? theme.colors.primary : theme.colors.onSurfaceVariant,
        }}
      >
        {label}
      </Text>
    </Pressable>
  );
}

async function cleanupManualAfterFailedUpload(
  manualId: number,
  queryClient: ReturnType<typeof useQueryClient>,
) {
  try {
    await manualsApi.delete(manualId);
    await queryClient.invalidateQueries({ queryKey: queryKeys.manuals });
  } catch {
    // Si la limpieza falla, preservamos el error original de subida.
  }
}

async function createSelectionFile({
  uri,
  name,
  type,
  file,
}: {
  uri: string;
  name: string;
  type: string;
  file?: File | null;
}): Promise<UploadSelectionFile> {
  if (Platform.OS === "web" && file instanceof File) {
    return {
      uri,
      name,
      type,
      file,
      previewUri: URL.createObjectURL(file),
      isObjectUrl: true,
    };
  }

  return {
    uri,
    name,
    type,
    file: file ?? null,
    previewUri: uri,
    isObjectUrl: false,
  };
}

function revokePreviewUrls(files: UploadSelectionFile[]) {
  if (Platform.OS !== "web") {
    return;
  }

  for (const file of files) {
    if (file.isObjectUrl) {
      URL.revokeObjectURL(file.previewUri);
      if (file.uri.startsWith("blob:")) {
        URL.revokeObjectURL(file.uri);
      }
    }
  }
}

function getWebImageGridLayout(count: number): { columns: number; rows: number } {
  if (count <= 1) {
    return { columns: 1, rows: 1 };
  }

  if (count === 2) {
    return { columns: 2, rows: 1 };
  }

  if (count <= 4) {
    return { columns: 2, rows: 2 };
  }

  if (count <= 6) {
    return { columns: 3, rows: 2 };
  }

  if (count <= 9) {
    return { columns: 3, rows: 3 };
  }

  return { columns: 4, rows: 3 };
}
