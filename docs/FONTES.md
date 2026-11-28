# Fontes e referências do ParkFinder

Registro de **todas** as fontes de dados, documentos e ferramentas consultadas durante o desenvolvimento (TCC II), para citação na monografia.
Cada entrada indica a referência no formato ABNT (NBR 6023), a data de acesso e **como foi usada**.

> Convenção: novas fontes são adicionadas aqui no momento em que forem usadas, com data de acesso.

---

## 1. Dados geoespaciais — regiões de Ouro Branco-MG

### 1.1 OpenStreetMap (fonte efetivamente utilizada)

**Referência:**
OPENSTREETMAP CONTRIBUTORS. **OpenStreetMap**. [S. l.]: OpenStreetMap Foundation, 2026. Dados disponibilizados sob a licença Open Database License (ODbL). Disponível em: https://www.openstreetmap.org. Acesso em: 25 nov. 2026.

**Como foi acessado:** consulta à Overpass API (https://overpass-api.de/api/interpreter) em 25/11/2026, base de dados OSM de `2026-11-25T21:12:36Z`.
- Consulta: [`scripts/regioes/consulta_overpass.overpassql`](../scripts/regioes/consulta_overpass.overpassql)
- Resposta bruta salva: [`data/raw/osm_ouro_branco_bairros_2026-11-25.json`](../data/raw/osm_ouro_branco_bairros_2026-11-25.json)

**Como foi usado:** o OSM possui um **ponto de referência** (tags `place=suburb` / `place=neighbourhood`) para 30 bairros de Ouro Branco-MG, mas **não** possui o polígono (limite) desses bairros. Esses pontos foram usados como geradores dos polígonos aproximados (ver Seção 3).

Pontos das regiões do estudo de caso:

| Região (TCC) | Nome no OSM | Elemento OSM | Latitude | Longitude |
|---|---|---|---|---|
| Centro | Centro | node/4731189861 | -20.5235667 | -43.6931370 |
| Pioneiros | Pioneiros | node/4731189848 | -20.5106195 | -43.7101931 |
| Primeiro de Maio | Primeiro de Maio | node/4731189856 | -20.5330114 | -43.7178562 |
| Siderurgia | Siderurgia | node/4731189849 | -20.5168898 | -43.7022538 |
| Luzia Augusta | Luzia Augusta da Silva | node/4731189860 | -20.5192662 | -43.6867855 |

Observação: o OSM só tem polígono (relação `admin_level=10`) para 4 bairros: Bairro das Flores, Nova Serrana, Minas Talco e São Geraldo. Nenhum deles faz parte do estudo de caso, por isso não foram usados.

Observação 2: existem outros municípios chamados "Ouro Branco" (AL e RN). Por isso, a consulta filtra pela área do estado de Minas Gerais (`ISO3166-2=BR-MG`, relação OSM 314883).

### 1.2 IBGE: Malha de Bairros do Censo 2022 (consultada, **não contém Ouro Branco**)

**Referência:**
INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA (IBGE). **Malha de bairros: Censo Demográfico 2022**. Rio de Janeiro: IBGE, 2024. Arquivo `MG_bairros_CD2022.zip` (shapefile, SIRGAS 2000). Disponível em: https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/bairros/shp/UF/MG_bairros_CD2022.zip. Acesso em: 25 nov. 2026.

**Como foi usado:** o arquivo foi baixado e verificado em 25/11/2026. Ele contém bairros de apenas **55 dos 853 municípios de Minas Gerais**, ou seja, só daqueles com bairros oficialmente reconhecidos na malha censitária. **Ouro Branco não está incluído.** Essa constatação justifica o uso do OSM com aproximação por Voronoi.

### 1.3 Legislação municipal de Ouro Branco (consultada, sem dados vetoriais de bairros)

A busca por limites oficiais de bairros encontrou apenas o Plano Diretor e a lei de zoneamento. Eles delimitam **perímetro urbano, macrozonas e setores** em anexos cartográficos (PDF), mas **não** delimitam bairros em formato vetorial.

- OURO BRANCO (MG). **Lei nº 1.619, de 2007**. Institui o Plano Diretor do Município de Ouro Branco. Disponível em: https://www.ourobranco.mg.gov.br/abrir_arquivo.aspx/Leis_Municipais_1619_2007?cdLocal=5&arquivo=%7BE5EE7C5C-6AE1-2DDE-AB82-B8B8BECDC7DE%7D.pdf. Acesso em: 25 nov. 2026.
- OURO BRANCO (MG). **Plano Diretor: texto compilado (2022)**. Disponível em: https://www.ourobranco.mg.gov.br/abrir_arquivo.aspx/PLANODIRETORCOMPILADO___2022?cdLocal=2&arquivo=%7BE3C8BBCA-6C28-6BDE-ED73-E387CA37DBDD%7D.pdf. Acesso em: 25 nov. 2026.
- OURO BRANCO (MG). **Lei nº 1.794, de 2010**. Dispõe sobre o uso, a ocupação e o parcelamento do solo (zoneamento). Disponível em: https://www.ourobranco.mg.gov.br/abrir_arquivo.aspx/Leis_Municipais_1794_2010?cdLocal=5&arquivo=%7BD70075AC-11CE-53D3-D2A3-11C4D3CD8BC1%7D.pdf. Acesso em: 25 nov. 2026.
- OURO BRANCO (MG). **Lei nº 2.026, de 2014**. Altera áreas urbanas e de expansão urbana. Disponível em: https://ourobranco.mg.gov.br/abrir_arquivo.aspx/Leis_Municipais_2026_2014?arquivo=%7BD60C4D2B-B06D-D4B4-4ACA-DAAEABBDAAEB%7D.pdf&cdLocal=5. Acesso em: 25 nov. 2026.
- CÂMARA MUNICIPAL DE OURO BRANCO. **Legislação: Plano Diretor**. Lista as alterações, incluindo a Lei nº 2.882/2025. Disponível em: https://www.ourobranco.cam.mg.gov.br/legislacao/tema/plano-diretor. Acesso em: 25 nov. 2026.

> ⚠️ O conteúdo desses PDFs ainda **não foi lido em detalhe**. Apenas se verificou que não trazem limites de bairros em formato utilizável. Antes de citar, confira o texto original.

### 1.4 Fontes secundárias encontradas (a verificar antes de citar)

- GEOAPLICADA. **Limites de bairros do Brasil**. Disponível em: https://www.geoaplicada.com/dados/limites-de-bairros-do-brasil/. Acesso em: 25 nov. 2026. (Explica a origem da malha de bairros do IBGE.)
- Dissertação/tese da UFMG sobre segregação socioespacial em cidades siderúrgicas (Ouro Branco). Disponível em: https://repositorio.ufmg.br/server/api/core/bitstreams/aeef2144-ce3f-476b-a45c-1c7bd6a318b6/content. Acesso em: 25 nov. 2026. (Pode ajudar a caracterizar os bairros no estudo de caso. **Não lida.** Completar autor, título e ano.)

### 1.5 Estacionamentos no OpenStreetMap

**Como foi acessado:** consulta à Overpass API em 26/11/2026, base OSM de `2026-11-26T00:21:13Z`, com as tags `amenity=parking`, `amenity=parking_space` e `parking:*` em vias.
- Consulta: [`scripts/regioes/consulta_estacionamentos.overpassql`](../scripts/regioes/consulta_estacionamentos.overpassql)
- Resposta bruta: [`data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json`](../data/raw/osm_ouro_branco_estacionamentos_2026-11-26.json)

**Resultado:** apenas **9 áreas de estacionamento** mapeadas em Ouro Branco. Nenhuma tem nome. Só uma tem informação de cobrança (`fee=yes`, `access=customers`). Não há estacionamento em via (`parking:*`) mapeado.
**Como foi usado:** os 9 pontos são importados como base inicial. Os demais dados (nome, se é pago, preço, horário) serão completados por **levantamento de campo** do autor, registrado com a origem `levantamento`.

### 1.6 Pontos de interesse e ruas (zonas da cidade inteira)

**Como foi acessado:** consultas à Overpass API em 27/11/2026.
- Pontos de interesse (escolas, comércio, serviços, igrejas, praças, parques): servidor principal `overpass-api.de`, base OSM `2026-11-27T18:12:03Z`, 250 elementos. Consulta: [`scripts/regioes/consulta_pois.overpassql`](../scripts/regioes/consulta_pois.overpassql). Resposta: [`data/raw/osm_ouro_branco_pois_2026-11-27.json`](../data/raw/osm_ouro_branco_pois_2026-11-27.json).
- Ruas (`highway`): o servidor principal estava sobrecarregado (HTTP 502), então foi usado o **espelho** `overpass.kumi.systems`, cuja base OSM é de `2026-06-01T08:52:28Z` (mais antiga), com 1.341 trechos. Consulta: [`scripts/regioes/consulta_ruas.overpassql`](../scripts/regioes/consulta_ruas.overpassql). Resposta: [`data/raw/osm_ouro_branco_ruas_2026-11-27.json`](../data/raw/osm_ouro_branco_ruas_2026-11-27.json).

**Observação sobre a cobertura:** o comércio está pouco mapeado no OSM (13 lojas e 5 restaurantes). Escolas (20), igrejas (49) e praças e parques (39) estão bem representados. O gerador aceita um CSV de pontos levantados em campo (`--extra`) para completar o comércio.

---

## 2. Ferramentas e serviços

- OPENSTREETMAP FOUNDATION. **Nominatim Usage Policy**. Disponível em: https://operations.osmfoundation.org/policies/nominatim/. Acesso em: 26 nov. 2026. (Regras do serviço de geocodificação: no máximo 1 requisição por segundo, identificação da aplicação e **proibição de autocompletar enquanto o usuário digita**. Por isso a busca do destino é feita ao confirmar e passa por um proxy com cache no back-end.)
- OVERPASS API. **Overpass API**. Disponível em: https://overpass-api.de. Acesso em: 25 nov. 2026. (Extração dos dados do OSM.)
- GILLIES, S. *et al.* **Shapely**: manipulation and analysis of geometric objects. Versão 2.x. 2025. Disponível em: https://github.com/shapely/shapely. Acesso em: 25 nov. 2026. (Cálculo do diagrama de Voronoi e dos recortes.)
- PYSHP. **pyshp**: Python Shapefile Library. Disponível em: https://github.com/GeospatialPython/pyshp. Acesso em: 25 nov. 2026. (Leitura do shapefile do IBGE.)
- OPENSTREETMAP FOUNDATION. **Standard tile layer** (tile.openstreetmap.org). Disponível em: https://operations.osmfoundation.org/policies/tiles/. Acesso em: 25 nov. 2026. (Mapa de fundo da prévia `docs/previa_regioes.html`. A política de uso proíbe uso intenso; para o app em produção, avaliar um provedor de tiles próprio ou outro serviço.)
- LEAFLET CONTRIBUTORS. **Leaflet**. Versão 1.9.4. Disponível em: https://leafletjs.com. Acesso em: 25 nov. 2026. (Mapa da prévia; já citado no TCC I.)

### 2.1 Back-end (bibliotecas adotadas em 25/11/2026)

FastAPI, PostgreSQL/PostGIS, Docker, JWT e bcrypt já estão referenciados no TCC I. Bibliotecas novas:

- BAYER, M. **SQLAlchemy**: the Python SQL toolkit and object relational mapper. Versão 2.0. Disponível em: https://www.sqlalchemy.org. Acesso em: 25 nov. 2026. (ORM assíncrono.)
- GEOALCHEMY2 CONTRIBUTORS. **GeoAlchemy 2**. Disponível em: https://geoalchemy-2.readthedocs.io. Acesso em: 25 nov. 2026. (Tipos geométricos do PostGIS no SQLAlchemy.)
- MAGICSTACK. **asyncpg**: a fast PostgreSQL database client library for Python/asyncio. Disponível em: https://github.com/MagicStack/asyncpg. Acesso em: 25 nov. 2026.
- BAYER, M. **Alembic**: database migrations tool for SQLAlchemy. Disponível em: https://alembic.sqlalchemy.org. Acesso em: 25 nov. 2026.
- PYDANTIC. **Pydantic**. Versão 2. Disponível em: https://docs.pydantic.dev. Acesso em: 25 nov. 2026. (Validação dos dados; citada indiretamente no TCC I via FastAPI.)
- PADILLA, J. **PyJWT**. Disponível em: https://pyjwt.readthedocs.io. Acesso em: 25 nov. 2026. (Implementação de JWT.)
- PYCA. **bcrypt**: modern password hashing for your software and your servers. Disponível em: https://github.com/pyca/bcrypt. Acesso em: 25 nov. 2026.
- KREKEL, H. *et al.* **pytest**. Disponível em: https://pytest.org. Acesso em: 25 nov. 2026. (Testes unitários e de integração.)
- POSTGIS PROJECT. **postgis/postgis** (imagem Docker 16-3.4). Disponível em: https://hub.docker.com/r/postgis/postgis. Acesso em: 25 nov. 2026.

### 2.2 Padrões

- BUTLER, H. *et al.* **RFC 7946**: the GeoJSON format. [S. l.]: IETF, 2016. Disponível em: https://www.rfc-editor.org/rfc/rfc7946. Acesso em: 25 nov. 2026. (Formato das regiões e da disponibilidade devolvidos pela API.)
- HARDT, D. **RFC 6749**: the OAuth 2.0 authorization framework. [S. l.]: IETF, 2012. Disponível em: https://www.rfc-editor.org/rfc/rfc6749. Acesso em: 25 nov. 2026. (Fluxo de login por senha usado no `/auth/login`.)

### 2.3 Aplicativo mobile (adotado em 26/11/2026)

- EXPO. **Expo SDK 58**: documentação. Disponível em: https://docs.expo.dev/versions/v58.0.0/. Acesso em: 26 nov. 2026. (Plataforma do app em React Native, com Expo Router, expo-location, expo-secure-store e expo-notifications.)
- META OPEN SOURCE. **React Native**. Versão 0.88. Disponível em: https://reactnative.dev. Acesso em: 26 nov. 2026.
- REACT NATIVE MAPS CONTRIBUTORS. **react-native-maps**. Versão 1.29. Disponível em: https://github.com/react-native-maps/react-native-maps. Acesso em: 26 nov. 2026. (Mapa nativo com polígonos das regiões, marcadores de estacionamento e camada de tiles do OSM.)
- OPENSTREETMAP FOUNDATION. **Tile Usage Policy**. Disponível em: https://operations.osmfoundation.org/policies/tiles/. Acesso em: 26 nov. 2026. (Os tiles padrão do OSM servem para o protótipo e exigem atribuição visível ("© OpenStreetMap", exibida no mapa). Uso em escala exige outro provedor de tiles.)
- SOFTWARE MANSION. **react-native-svg**. Versão 15.16. Disponível em: https://github.com/software-mansion/react-native-svg. Acesso em: 26 nov. 2026. (Medidor circular da chance de estacionar.)

---

## 3. Referências metodológicas

### 3.1 Diagrama de Voronoi (aproximação dos limites dos bairros)

- AURENHAMMER, F. Voronoi diagrams: a survey of a fundamental geometric data structure. **ACM Computing Surveys**, v. 23, n. 3, p. 345-405, 1991. DOI: 10.1145/116873.116880.
- OKABE, A. *et al.* **Spatial tessellations**: concepts and applications of Voronoi diagrams. 2. ed. Chichester: Wiley, 2000.

**Decisão metodológica (registrada em 25/11/2026):** como não há limites oficiais de bairros em formato vetorial para Ouro Branco (Seções 1.2 e 1.3), cada bairro foi aproximado pela sua **célula de Voronoi**, ou seja, a área mais próxima do ponto do bairro no OSM do que de qualquer outro ponto de bairro. Para que as células da borda não fiquem ilimitadas, cada uma foi recortada por um círculo de **700 m** em torno do próprio ponto. O cálculo usa uma projeção equiretangular local em metros, adequada à escala de uma cidade.
- Script: [`scripts/regioes/gerar_voronoi.py`](../scripts/regioes/gerar_voronoi.py)
- Resultado: [`data/regioes/ouro_branco_bairros_voronoi.geojson`](../data/regioes/ouro_branco_bairros_voronoi.geojson)
- **Limitação a declarar no TCC:** os polígonos são aproximações e podem não coincidir com os limites percebidos pelos moradores. Eles podem ser refinados manualmente, com conhecimento local ou desenho em ferramenta como o geojson.io, sem alterar o sistema.

### 3.2 Incentivo à participação em crowdsensing

- JAIMES, L. G.; VERGARA-LAURENS, I. J.; RAIJ, A. A survey of incentive techniques for mobile crowd sensing. **IEEE Internet of Things Journal**, v. 2, n. 5, p. 370-380, 2015. DOI: 10.1109/JIOT.2015.2409151.

**Uso:** fundamenta os incentivos não monetários adotados: retorno do impacto da contribuição ("motoristas ajudados"), pontos e conquistas. Ranking com apelido fica para uma etapa posterior.

### 3.3 Avaliação de previsões probabilísticas

- BRIER, G. W. Verification of forecasts expressed in terms of probability. **Monthly Weather Review**, v. 78, n. 1, p. 1-3, 1950.

**Uso:** cada viagem guarda a chance que o app mostrou e o resultado informado pelo motorista. O escore de Brier (erro quadrático médio entre a chance mostrada e o resultado 0/1) e a taxa de sucesso por classe medem a qualidade das previsões. Isso complementa a validação por amostragem da Seção 4.12.

### 3.4 Zonas da cidade (polos de atração)

- ESTER, M.; KRIEGEL, H.-P.; SANDER, J.; XU, X. A density-based algorithm for discovering clusters in large spatial databases with noise. In: INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING (KDD-96), 2., 1996, Portland. **Proceedings** [...]. Menlo Park: AAAI Press, 1996. p. 226-231. (DBSCAN: agrupamento dos pontos de interesse por densidade.)
- MACQUEEN, J. Some methods for classification and analysis of multivariate observations. In: BERKELEY SYMPOSIUM ON MATHEMATICAL STATISTICS AND PROBABILITY, 5., 1967, Berkeley. **Proceedings** [...]. Berkeley: University of California Press, 1967. v. 1, p. 281-297. (k-means: divisão dos polos grandes.)
- SERRA, J. **Image analysis and mathematical morphology**. London: Academic Press, 1982. (Fechamento morfológico usado para formar a mancha urbana a partir das ruas.)
- SHAPELY. **shapely.coverage_simplify**. Versão 2.2. Disponível em: https://shapely.readthedocs.io. Acesso em: 27 nov. 2026. (Simplificação conjunta que mantém as bordas compartilhadas entre zonas vizinhas.)

**Método (27/11/2026)**, script [`scripts/regioes/gerar_zonas.py`](../scripts/regioes/gerar_zonas.py), resultado [`data/regioes/ouro_branco_zonas.geojson`](../data/regioes/ouro_branco_zonas.geojson), prévia `docs/previa_zonas.html`:
1. **Mancha urbana**: buffer de 45 m das ruas locais (vias `unclassified` só se pavimentadas: 98 de 143 eram de terra), fechamento morfológico de 80 m e descarte de manchas pequenas e isoladas.
2. **Zonas de bairro**: Voronoi dos 30 pontos de bairro do OSM, recortado pela mancha.
3. **Polos de atração**: DBSCAN ponderado (raio de 170 m, peso mínimo 3). Pesos: escola 3; comércio e serviços 2; igreja, praça e parque 1. Cada polo tem buffer de 110 m. Polos acima de 15 ha são divididos por k-means e Voronoi. Uma escola sozinha forma um polo; um comércio sozinho, não.
4. **Zonas finais**: polos + restante de cada bairro. Fragmentos menores que 1,5 ha são incorporados ao vizinho. A simplificação é conjunta (tolerância de 4 m), sem sobreposições.

**Resultado:** 54 zonas (30 de bairro + 24 polos) cobrindo 15,9 km² de área urbana.

---

## 4. Decisões de projeto (mudanças e detalhamentos em relação ao TCC I)

Registro para a monografia do TCC II: o que mudou em relação ao documento do TCC I e por quê.

| Data | Decisão | Justificativa |
|---|---|---|
| 25/11/2026 | O cliente passa a ser um **aplicativo mobile** (proposta: React Native + Expo), não uma aplicação web. | O crowdsensing depende do GPS do celular no momento da contribuição. Manter React preserva a base tecnológica do TCC I. O contêiner de front-end (Nginx) sai da Figura 4. |
| 25/11/2026 | Estudo de caso mantido **apenas em Ouro Branco-MG**. | Coerência com a justificativa do trabalho (municípios pequenos), densidade de contribuições por região e viabilidade da validação presencial (Seção 4.12). |
| 25/11/2026 | Regiões aproximadas por **Voronoi** sobre pontos do OSM (ver Seção 3.1). | Não há limites oficiais de bairros em formato vetorial (IBGE e prefeitura). |
| 25/11/2026 | O atributo `occupied` do diagrama ER passa a se chamar **`found_spot`** (true = encontrou vaga). | Alinha o nome à pergunta feita ao usuário e à fórmula do índice (N_sim), evitando a inversão de sentido. |
| 25/11/2026 | A localização da contribuição é armazenada como **`geometry(Point, 4326)`** com índice GiST, em vez de colunas `latitude`/`longitude` decimais. A geometria da região é `MultiPolygon` 4326, também com GiST. | Permite `ST_Contains` indexado, conforme a Seção 2.5. A API continua recebendo e devolvendo latitude/longitude. |
| 25/11/2026 | Contribuição fora de qualquer região é **guardada com `region_id` nulo**, e não rejeitada. | Preserva o histórico para expansões futuras de regiões e para análises. |
| 25/11/2026 | **Um voto por usuário por região** dentro da janela (vale o mais recente). | Mitiga manipulação e ruído: um único usuário não consegue atingir sozinho o mínimo de 5 contribuições. Complementa o requisito de autenticação (Seção 4.10). |
| 25/11/2026 | Data/hora da contribuição definida pelo **servidor**. | Evita relógios errados ou adulterados nos aparelhos. |
| 25/11/2026 | Parâmetros da classificação (janela, mínimo, limiares) **configuráveis** por variável de ambiente e sobrescrevíveis por consulta; parâmetro `as_of` reconstrói a classificação de um instante passado. | Viabiliza a calibração empírica (Seção 4.6) e a validação por amostragem (Seção 4.12). |
| 25/11/2026 | Back-end **assíncrono** (SQLAlchemy async + asyncpg). | Coerente com a motivação do FastAPI apresentada na Seção 2.7. |
| 25/11/2026 | Senha armazenada em `password_hash` (bcrypt), e não em `password` como no ER. Exclusão de usuário anonimiza os registros (`user_id` → nulo). | Segurança (Seção 4.10) e LGPD. |
| 25/11/2026 | Entidade `Prediction` criada mas **não usada**; `Statistics` mantém o total e a última atualização por cidade. | Arquitetura preparada para ML (trabalhos futuros), conforme o TCC I. |
| 26/11/2026 | **Fluxo orientado ao destino**: o motorista informa para onde vai, vê a chance de estacionar na região do destino e, ao chegar, responde se conseguiu. A resposta vira uma contribuição (`origin = trip`). | Pedido do autor. Torna a informação útil antes do deslocamento e associa cada feedback a uma viagem real. A contribuição espontânea ("vagas aqui agora?") continua existindo (`origin = spontaneous`). |
| 26/11/2026 | Nova entidade **Trip** (viagem), que guarda o destino, a região, a **chance mostrada** (nível, índice e base de contribuições), a chegada e o feedback. | Permite avaliar as previsões com o resultado real (Brier, Seção 3.3), a partir de dados de uso e sem depender só de observação presencial. |
| 26/11/2026 | Data do feedback = **momento da chegada** (ou o momento da resposta, se a chegada não foi registrada). Feedback aceito por até **3 horas** após o início da viagem. A localização é o GPS da resposta se estiver a até 500 m do destino; caso contrário, o próprio destino. | O feedback descreve a situação no destino quando o motorista chegou, não quando respondeu (por exemplo, a partir de uma notificação). |
| 26/11/2026 | Nova entidade **ParkingLot** (estacionamentos públicos e pagos), carregada do OSM e completada por levantamento de campo. | Pedido do autor. O OSM tem só 9 áreas, sem nome nem preço (Seção 1.5). |
| 26/11/2026 | Com menos de 5 contribuições, o app mostra **"poucos dados agora"**, sem porcentagem enganosa. Uma estimativa pelo histórico (mesmo dia e horário) fica como extensão futura. | Fidelidade ao modelo da Seção 4.6. |
| 26/11/2026 | Busca de destino por **proxy no back-end** para o Nominatim, com cache, limite de 1 req/s e busca só ao confirmar. | Cumpre a política de uso do Nominatim e não expõe o IP do usuário ao serviço externo (LGPD). |
| 26/11/2026 | **Incentivos**: pontos (10 por feedback de viagem, 5 por contribuição espontânea, no máximo uma pontuação por região a cada hora), conquistas, sequência de dias e "motoristas ajudados". | O sistema depende da participação (Seção 3.2). O limite por região e hora impede ganhar pontos repetindo envios. |
| 26/11/2026 | O **app é só para motoristas**. A administração (regiões e estacionamentos) é feita pela API/Swagger e, se necessário, por um painel web no futuro. | Editar polígonos e cadastros no celular é pouco prático. |
| 26/11/2026 | **Notificações locais** (agendadas no aparelho) para lembrar o feedback. Prioridade baixa. | Não exigem servidor de push e funcionam no Expo Go. |
| 26/11/2026 | App em **React Native com Expo (SDK 58)**, testado pelo **Expo Go**. No celular, o **react-native-maps** substitui o Leaflet do TCC I, mantendo a base cartográfica do **OpenStreetMap** (camada `UrlTile`, com atribuição). | O Leaflet é uma biblioteca para navegador. O react-native-maps é o mapa nativo disponível no Expo Go e mantém React e OSM, coerentes com o TCC I. |
| 26/11/2026 | Detecção de chegada **com o app aberto** (GPS em primeiro plano, raio de 150 m), além do botão "Cheguei". O lembrete de feedback é uma notificação local 20 min após o início da viagem. | O Expo Go não permite localização em segundo plano. Uma *development build* com geofencing fica como evolução. |
| 26/11/2026 | O app descobre o endereço da API pelo IP do computador que serve o Expo (porta 8000), ou por `EXPO_PUBLIC_API_URL`. | Permite testar no celular na mesma rede Wi-Fi sem configuração. |
| 27/11/2026 | Regiões passam a cobrir a **cidade inteira** com **54 zonas**: 30 de bairro + 24 **polos de atração** (escolas, comércio, serviços, praças, igrejas), substituindo as 5 regiões do estudo de caso. | Pedido do autor: dentro de um mesmo bairro a facilidade de estacionar muda muito perto desses pontos. O método está na Seção 3.4. |
| 27/11/2026 | **Efeito colateral a acompanhar:** com mais zonas, cada uma recebe menos contribuições e fica "insuficiente" com mais frequência (*cold start*, Seção 4.7). | A janela, o mínimo de contribuições e uma eventual agregação "polo → bairro" quando faltam dados entram na calibração. |
| 27/11/2026 | A disponibilidade pode ser pedida **sem os polígonos** (`?geometry=false`). O app baixa os polígonos uma vez e atualiza só os níveis a cada 30 s (12 KB em vez de 171 KB). | Economia de dados móveis e bateria com 54 zonas. |
| 27/11/2026 | App: abas JavaScript (`expo-router/js-tabs`) no lugar das abas nativas. | Na barra nativa do iOS o conteúdo passa por baixo, e ela cobria os botões inferiores do mapa. |
| 27/11/2026 | **Verificação de e-mail adiada.** | Exige um provedor de envio de e-mail (conta, credenciais, domínio) e aumenta a barreira de entrada justamente na fase de recrutar voluntários para a coleta. Proposta para mais adiante: código de 6 dígitos por e-mail, exigido só para contribuir. |
