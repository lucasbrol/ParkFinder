/**
 * Componentes de interface compartilhados: botões, campos, cartões, avisos, estados
 * vazios, esqueleto de carregamento e o cartão inferior do mapa.
 */
import type { ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type StyleProp,
  type TextInputProps,
  type ViewStyle,
} from 'react-native';
import Animated, { FadeIn, FadeInDown, FadeOut, FadeOutDown } from 'react-native-reanimated';

import { Icon, type IconName } from '@/components/icon';
import { colors, FONT_SCALE_MAX, radius, shadow, space, type } from '@/lib/theme';

type Variant = 'primary' | 'secondary' | 'success' | 'danger' | 'ghost';

const variantStyle: Record<Variant, { bg: string; fg: string; border?: string }> = {
  primary: { bg: colors.primary, fg: colors.textOnPrimary },
  secondary: { bg: colors.card, fg: colors.text, border: colors.border },
  success: { bg: colors.success, fg: colors.textOnPrimary },
  danger: { bg: colors.danger, fg: colors.textOnPrimary },
  ghost: { bg: 'transparent', fg: colors.primary },
};

export function Button({
  title,
  onPress,
  variant = 'primary',
  icon,
  loading = false,
  disabled = false,
  big = false,
  accessibilityHint,
  style,
}: {
  title: string;
  onPress: () => void;
  variant?: Variant;
  icon?: IconName;
  loading?: boolean;
  disabled?: boolean;
  big?: boolean;
  accessibilityHint?: string;
  style?: StyleProp<ViewStyle>;
}) {
  const v = variantStyle[variant];
  const off = disabled || loading;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: off, busy: loading }}
      onPress={onPress}
      disabled={off}
      style={({ pressed }) => [
        styles.button,
        big && styles.buttonBig,
        { backgroundColor: v.bg, borderColor: v.border ?? v.bg },
        disabled ? styles.disabled : pressed && styles.pressed,
        style,
      ]}>
      {loading ? (
        <ActivityIndicator color={v.fg} />
      ) : (
        <View style={styles.buttonContent}>
          {icon && <Icon name={icon} size={big ? 24 : 19} color={v.fg} />}
          <Text
            style={[styles.buttonText, big && styles.buttonTextBig, { color: v.fg }]}
            maxFontSizeMultiplier={FONT_SCALE_MAX}>
            {title}
          </Text>
        </View>
      )}
    </Pressable>
  );
}

/** Botão redondo só com ícone (flutuante sobre o mapa ou na barra de um cartão). */
export function IconButton({
  icon,
  label,
  onPress,
  size = 48,
  color = colors.primary,
  floating = true,
  style,
}: {
  icon: IconName;
  /** Lido pelo leitor de tela (o botão não tem texto). */
  label: string;
  onPress: () => void;
  size?: number;
  color?: string;
  floating?: boolean;
  style?: StyleProp<ViewStyle>;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      hitSlop={8}
      onPress={onPress}
      style={({ pressed }) => [
        styles.iconButton,
        { width: size, height: size, borderRadius: size / 2 },
        floating && styles.iconButtonFloating,
        pressed && styles.pressed,
        style,
      ]}>
      <Icon name={icon} size={size * 0.5} color={color} />
    </Pressable>
  );
}

export function Field({ label, ...props }: TextInputProps & { label: string }) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        placeholderTextColor={colors.textMuted}
        accessibilityLabel={label}
        style={styles.input}
        {...props}
      />
    </View>
  );
}

export function Card({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[styles.card, style]}>{children}</View>;
}

/** Caixa de seleção acessível (ex.: aceite da Política de Privacidade). */
export function Checkbox({
  checked,
  onChange,
  children,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  children: ReactNode;
}) {
  return (
    <View style={styles.checkRow}>
      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked }}
        hitSlop={10}
        onPress={() => onChange(!checked)}
        style={[styles.checkBox, checked && styles.checkBoxOn]}>
        {checked && <Icon name="checkmark" size={18} color={colors.textOnPrimary} />}
      </Pressable>
      <View style={styles.flex}>{children}</View>
    </View>
  );
}

/** Aviso com ação opcional ("Tentar de novo", "Abrir Ajustes"). */
export function Banner({
  tone = 'danger',
  icon,
  message,
  actionLabel,
  onAction,
}: {
  tone?: 'danger' | 'warning';
  icon?: IconName;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  const danger = tone === 'danger';
  const fg = danger ? colors.danger : colors.warningText;
  return (
    <Animated.View
      entering={FadeIn}
      exiting={FadeOut}
      accessibilityRole="alert"
      style={[styles.banner, { backgroundColor: danger ? colors.dangerSoft : colors.warningSoft }]}>
      <Icon name={icon ?? (danger ? 'cloud-offline' : 'information-circle')} size={20} color={fg} />
      <Text style={[styles.bannerText, { color: fg }]} maxFontSizeMultiplier={FONT_SCALE_MAX}>
        {message}
      </Text>
      {actionLabel && onAction && (
        <Pressable accessibilityRole="button" hitSlop={8} onPress={onAction}>
          <Text style={[styles.bannerAction, { color: fg }]} maxFontSizeMultiplier={FONT_SCALE_MAX}>
            {actionLabel}
          </Text>
        </Pressable>
      )}
    </Animated.View>
  );
}

/** Lista vazia: ícone, título e explicação do que fazer. */
export function EmptyState({ icon, title, message }: { icon: IconName; title: string; message?: string }) {
  return (
    <View style={styles.empty} accessible accessibilityLabel={message ? `${title}. ${message}` : title}>
      <View style={styles.emptyIcon}>
        <Icon name={icon} size={26} color={colors.textMuted} />
      </View>
      <Text style={styles.emptyTitle}>{title}</Text>
      {message && <Text style={styles.emptyMessage}>{message}</Text>}
    </View>
  );
}

/** Bloco cinza no lugar do conteúdo enquanto carrega. */
export function Skeleton({
  height = 16,
  width = '100%',
  style,
}: {
  height?: number;
  width?: number | `${number}%`;
  style?: StyleProp<ViewStyle>;
}) {
  return <View style={[styles.skeleton, { height, width }, style]} accessibilityElementsHidden />;
}

/** Título de seção com ícone opcional. */
export function SectionTitle({ children, icon }: { children: string; icon?: IconName }) {
  return (
    <View style={styles.sectionRow} accessibilityRole="header">
      {icon && <Icon name={icon} size={18} color={colors.text} />}
      <Text style={type.heading}>{children}</Text>
    </View>
  );
}

/**
 * Cartão inferior do mapa: entra deslizando, tem um puxador visual e rola por dentro
 * quando o conteúdo passa da altura máxima, sem cobrir o mapa inteiro em telas pequenas.
 */
export function BottomSheet({
  children,
  maxHeight = '62%',
  footer,
}: {
  children: ReactNode;
  maxHeight?: `${number}%` | number;
  /** Ações fixas no rodapé (ficam sempre visíveis, fora da rolagem). */
  footer?: ReactNode;
}) {
  return (
    <Animated.View
      // Entrada curta (220 ms) e só ~25 px de deslocamento: o cartão nunca passa por
      // baixo da barra de abas. Deslizar desde fora da tela demorava e cruzava a barra.
      entering={FadeInDown.duration(220)}
      exiting={FadeOutDown.duration(150)}
      style={[styles.sheet, { maxHeight }]}>
      <View style={styles.handle} />
      <ScrollView
        style={styles.flexShrink}
        contentContainerStyle={styles.sheetContent}
        showsVerticalScrollIndicator={false}
        bounces={false}
        keyboardShouldPersistTaps="handled">
        {children}
      </ScrollView>
      {footer && <View style={styles.sheetFooter}>{footer}</View>}
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  flexShrink: { flexShrink: 1 },
  button: {
    minHeight: 48,
    paddingHorizontal: space.lg,
    borderRadius: radius.md,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonBig: { minHeight: 64, borderRadius: radius.lg },
  buttonContent: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  buttonText: { fontSize: 16, fontWeight: '600' },
  buttonTextBig: { fontSize: 19, fontWeight: '700' },
  pressed: { opacity: 0.85, transform: [{ scale: 0.98 }] },
  disabled: { opacity: 0.5 },
  iconButton: { alignItems: 'center', justifyContent: 'center', backgroundColor: colors.card },
  iconButtonFloating: { ...shadow.md },
  field: { gap: space.xs + 2 },
  label: { ...type.caption, fontSize: 14, fontWeight: '500' },
  input: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    paddingHorizontal: 14,
    paddingVertical: space.md,
    fontSize: 16,
    color: colors.text,
    backgroundColor: colors.card,
  },
  card: {
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    padding: space.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  checkRow: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  checkBox: {
    width: 26,
    height: 26,
    borderRadius: 7,
    borderWidth: 2,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.card,
  },
  checkBoxOn: { backgroundColor: colors.primary, borderColor: colors.primary },
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    borderRadius: radius.md,
    paddingHorizontal: space.md,
    paddingVertical: space.sm + 2,
    ...shadow.sm,
  },
  bannerText: { flex: 1, fontSize: 13, fontWeight: '500' },
  bannerAction: { fontSize: 13, fontWeight: '800', textDecorationLine: 'underline' },
  empty: { alignItems: 'center', paddingVertical: space.xl, paddingHorizontal: space.lg, gap: space.sm },
  emptyIcon: {
    width: 52,
    height: 52,
    borderRadius: 26,
    backgroundColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyTitle: { ...type.subtitle, textAlign: 'center' },
  emptyMessage: { ...type.caption, textAlign: 'center', lineHeight: 19 },
  skeleton: { backgroundColor: colors.skeleton, borderRadius: radius.sm },
  sectionRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm, marginTop: space.sm },
  sheet: {
    position: 'absolute',
    left: space.md,
    right: space.md,
    bottom: space.md,
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    paddingTop: space.sm,
    ...shadow.md,
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 5,
    borderRadius: 3,
    backgroundColor: colors.border,
    marginBottom: space.xs,
  },
  sheetContent: { paddingHorizontal: space.lg + 2, paddingBottom: space.md, gap: space.md + 2 },
  sheetFooter: {
    paddingHorizontal: space.lg + 2,
    paddingTop: space.sm,
    paddingBottom: space.lg,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
  },
});
