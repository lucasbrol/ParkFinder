import type { AvailabilityLevel, AvailabilitySource, PlaceKind, ReportKind } from './types';

export const colors = {
  primary: '#1D4ED8',
  primaryDark: '#1E3A8A',
  text: '#0F172A',
  textMuted: '#64748B',
  background: '#F8FAFC',
  card: '#FFFFFF',
  border: '#E2E8F0',
  danger: '#DC2626',
  success: '#16A34A',
  warning: '#D97706',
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

export const PLACE_ICON: Record<PlaceKind, string> = { home: '🏠', work: '💼', other: '⭐' };

/** Tipos de reporte ("Reportar algo"). */
export const reportKinds: Record<ReportKind, { icon: string; label: string; hint: string }> = {
  road_closed: { icon: '🚧', label: 'Rua fechada', hint: 'Obra, interdição ou bloqueio' },
  event: { icon: '🎪', label: 'Evento ou feira', hint: 'Movimento acima do normal' },
  enforcement: { icon: '👮', label: 'Fiscalização', hint: 'Agente de trânsito ou guincho' },
  lot_closed: { icon: '⛔', label: 'Estacionamento fechado', hint: 'Fechado ou lotado' },
  other: { icon: '⚠️', label: 'Outro', hint: 'Algo que atrapalha estacionar' },
};

export const radius = { sm: 8, md: 14, lg: 22 };

export const shadow = {
  shadowColor: '#0F172A',
  shadowOpacity: 0.15,
  shadowRadius: 12,
  shadowOffset: { width: 0, height: 4 },
  elevation: 6,
};
