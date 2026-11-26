/**
 * Rota inicial ("/"): só decide para onde ir. Sem sessão -> login; com sessão -> mapa.
 * Fica fora das rotas protegidas, então é sempre acessível (o app sempre abre em "/").
 */
import { Redirect } from 'expo-router';

import { useAuth } from '@/lib/auth';

export default function Index() {
  const { user } = useAuth();
  return <Redirect href={user ? '/map' : '/login'} />;
}
