/**
 * Tema do app: cores, escala de texto, espaçamentos, raios e sombras.
 * Toda tela e componente usa estes valores (um único sistema de estilo, StyleSheet).
 */
import type { IconName } from '@/components/icon';
import type { AvailabilityLevel, AvailabilitySource, PlaceKind, ReportKind } from './types';

export const colors = {
  primary: '#1D4ED8',
  primaryDark: '#1E3A8A',
  primarySoft: '#EFF6FF',
  text: '#0F172A',
  textMuted: '#64748B',
  textOnPrimary: '#FFFFFF',
  background: '#F8FAFC',
  card: '#FFFFFF',
  border: '#E2E8F0',
  overlay: 'rgba(15,23,42,0.45)',
  danger: '#DC2626',
  dangerSoft: '#FEF2F2',
  success: '#16A34A',
  warning: '#D97706',
  warningSoft: '#FFFBEB',
  warningText: '#92400E',
  skeleton: '#E2E8F0',
};

/** Espaçamentos (múltiplos de 4). */
export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 20, xxl: 24 };

export const radius = { sm: 8, md: 14, lg: 22, pill: 999 };

/** Escala de texto. Use sempre um destes estilos, sem tamanhos soltos. */
export const type = {
  display: { fontSize: 30, fontWeight: '800' as const, color: colors.text },
  title: { fontSize: 22, fontWeight: '800' as const, color: colors.text },
  heading: { fontSize: 18, fontWeight: '800' as const, color: colors.text },
  subtitle: { fontSize: 16, fontWeight: '700' as const, color: colors.text },
  body: { fontSize: 15, color: colors.text },
  bodyMuted: { fontSize: 15, color: colors.textMuted },
  caption: { fontSize: 13, color: colors.textMuted },
  small: { fontSize: 12, color: colors.textMuted },
  overline: {
    fontSize: 12,
    fontWeight: '700' as const,
    color: colors.textMuted,
    textTransform: 'uppercase' as const,
    letterSpacing: 0.4,
  },
};

/**
 * Limite do aumento de fonte (Tamanho do Texto do iOS) em textos sobre o mapa:
 * respeita a preferência do usuário sem estourar cartões e botões flutuantes.
 */
export const FONT_SCALE_MAX = 1.4;

export const shadow = {
  sm: {
    shadowColor: '#0F172A',
    shadowOpacity: 0.08,
    shadowRadius: 6,
    shadowOffset: { width: 0, height: 2 },
    elevation: 2,
  },
  md: {
    shadowColor: '#0F172A',
    shadowOpacity: 0.15,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 6,
  },
};

/** Cores e textos das classes do Quadro 3 do TCC (alta, média, baixa, insuficiente). */
export const levels: Record<AvailabilityLevel, { color: string; fill: string; label: string; short: string }> = {
  high: { color: '#16A34A', fill: 'rgba(22,163,74,0.35)', label: 'Alta chance de vaga', short: 'Alta' },
  medium: { color: '#D97706', fill: 'rgba(217,119,6,0.35)', label: 'Chance média de vaga', short: 'Média' },
  low: { color: '#DC2626', fill: 'rgba(220,38,38,0.35)', label: 'Baixa chance de vaga', short: 'Baixa' },
  insufficient: {
    color: '#64748B',
    fill: 'rgba(100,116,139,0.18)',
    label: 'Poucos dados agora',
    short: 'Sem dados',
  },
};

/** Origem da estimativa (mitigação do cold start), em texto curto. */
export const sourceText: Record<AvailabilitySource, string> = {
  live_zone: 'agora, nesta região',
  live_area: 'agora, no bairro',
  history: 'pelo histórico',
  none: 'poucos dados',
};

export const placeIcon: Record<PlaceKind, IconName> = { home: 'home', work: 'briefcase', other: 'star' };

/** Tipos de reporte ("Reportar algo"). */
export const reportKinds: Record<ReportKind, { icon: IconName; label: string; hint: string }> = {
  road_closed: { icon: 'construct', label: 'Rua fechada', hint: 'Obra, interdição ou bloqueio' },
  event: { icon: 'people', label: 'Evento ou feira', hint: 'Movimento acima do normal' },
  enforcement: { icon: 'shield-checkmark', label: 'Fiscalização', hint: 'Agente de trânsito ou guincho' },
  lot_closed: { icon: 'close-circle', label: 'Estacionamento fechado', hint: 'Fechado ou lotado' },
  other: { icon: 'alert-circle', label: 'Outro', hint: 'Algo que atrapalha estacionar' },
};
