import { MaterialCommunityIcons } from "@expo/vector-icons";

type MobileTabGlyphName = "library" | "explore" | "upload" | "settings";

type MobileTabGlyphProps = {
  glyph: MobileTabGlyphName;
  color: string;
  size?: number;
};

const GLYPH_NAMES: Record<MobileTabGlyphName, keyof typeof MaterialCommunityIcons.glyphMap> = {
  library: "bookshelf",
  explore: "compass-outline",
  upload: "upload-outline",
  settings: "account-circle-outline",
};

export function MobileTabGlyph({
  glyph,
  color,
  size = 24,
}: MobileTabGlyphProps) {
  return <MaterialCommunityIcons name={GLYPH_NAMES[glyph]} size={size} color={color} />;
}
