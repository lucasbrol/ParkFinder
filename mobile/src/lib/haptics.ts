/**
 * Vibração leve de confirmação (expo-haptics). Nunca interrompe o fluxo: no iOS o
 * motor não vibra em Modo de Pouca Energia, com a câmera ou o ditado ativos, e
 * qualquer falha é ignorada.
 */
import * as Haptics from 'expo-haptics';

const ignore = () => {};

export const haptics = {
  /** Toque em ação principal (ex.: "Ir para lá"). */
  tap: () => void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(ignore),
  /** Mudança de seleção (ex.: escolher o tipo de reporte). */
  select: () => void Haptics.selectionAsync().catch(ignore),
  /** Resposta enviada com sucesso. */
  success: () => void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(ignore),
  /** Algo deu errado. */
  error: () => void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error).catch(ignore),
};
