# ParkFinder: aplicativo mobile (Expo / React Native)

App do motorista. Fluxo:

1. **Mapa** com as regiões coloridas pela chance de vaga (atualiza a cada 30 s) e todos os estacionamentos: **P** verde = gratuito, **$** laranja = pago, cinza = sem informação.
2. **"Para onde você vai?"**: busca de endereço (ao confirmar) ou **toque longo no mapa**.
3. **Chance de estacionar** no destino, em destaque, com os estacionamentos próximos.
4. **Ir para lá** inicia a viagem. Perto do destino (150 m, com o app aberto) ou em **Cheguei**, o app pergunta **"Conseguiu estacionar?"**.
5. A resposta vira uma contribuição. O app mostra os pontos ganhos e quantos motoristas você já ajudou.

Também há o botão **"Vagas aqui agora?"** para contribuir sem viagem, a aba **Perfil** (pontos, nível, conquistas, histórico) e um **lembrete local** 20 min depois de iniciar a viagem.

## Como rodar no celular (Expo Go)

1. Suba a API na raiz do repositório: `docker compose up -d`
2. Neste diretório, rode `iniciar.cmd` (Windows) ou `npx expo start`.
3. Celular e computador na **mesma rede**. Abra o **Expo Go** e escaneie o QR code. No iPhone, use a câmera.
4. Na primeira vez, o Windows pergunta se o **Node.js** pode usar a rede: permita.

O app encontra a API sozinho pelo IP do computador (porta 8000). Para usar outro servidor, crie um `.env` com `EXPO_PUBLIC_API_URL=http://IP:8000/api/v1`. O endereço em uso aparece no rodapé da tela de login.

## Estrutura
```
src/
├── app/                  # telas (Expo Router)
│   ├── _layout.tsx       # sessão + rotas protegidas
│   ├── (auth)/           # login e cadastro
│   └── (app)/            # abas: mapa (index) e perfil
├── components/           # medidor da chance, busca, feedback, estacionamentos, UI
├── hooks/                # dados da cidade (atualização periódica) e GPS
└── lib/                  # cliente da API, autenticação, tipos, tema, notificações
```

## Verificações
```bash
npx tsc --noEmit     # tipos
npx expo lint        # lint
npx expo-doctor      # dependências
```

## Limitações do Expo Go
- Sem localização em segundo plano: a chegada só é detectada com o app aberto (há o botão "Cheguei" e o lembrete).
- Notificações **push** remotas não funcionam no Expo Go. As **locais**, usadas aqui, funcionam.
- Os tiles padrão do OpenStreetMap servem para o protótipo. Uso em escala exige outro provedor (política de uso do OSM).
