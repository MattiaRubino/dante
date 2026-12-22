# Inventario di partenza del piano 44

[Compatibilità](compatibilita.md) · [B00](blocchi.md#b00)

Confronto per percorso e SHA dei blob su alberi completi. [main](https://github.com/MattiaRubino/dante/commit/950384e7c899c0054c5eb50641e62151610f2fac) ha 3966 file e il [candidato](https://github.com/MattiaRubino/dante/commit/d4ccaf6051fa393036eed984ce6afce52e7f68d5) ne ha 4072. Le differenze interessano 173 percorsi, di cui 106 presenti solo nel candidato e 67 con contenuto diverso. Nessun file presente solo sul main di questa fotografia. Non sono stati esclusi materiali di laboratorio, prove, configurazioni o file generati. Le intestazioni indicano come trattare ciascuna famiglia in B00, senza qualificare automaticamente la correttezza semantica dei singoli file.

Ricalcolare il confronto alla ripresa. Per ogni riga coinvolta dal blocco riportare nella consegna percorso effettivo, esito di equivalenza, dipendenza e prova. Un file presente solo nel candidato potrebbe essere stato sostituito da un altro modulo nella nuova base.

## Artefatti generati · 16

Rigenerare dal servizio. Mai copiare a mano. B02.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`packages/api-client/openapi/dante-v1.openapi.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/openapi/dante-v1.openapi.json) | Diverso |
| [`packages/api-client/src/generated/dante.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/dante.ts) | Diverso |
| [`packages/api-client/src/generated/model/chatChange.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatChange.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatChangeBody.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatChangeBody.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatExchange.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatExchange.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatItem.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatItem.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatLibrary.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatLibrary.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatLibraryBody.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatLibraryBody.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatPage.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatPage.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatQuery.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatQuery.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatReceipt.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatReceipt.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatSend.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatSend.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatSendBody.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatSendBody.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatWindow.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatWindow.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/chatWindowBody.zod.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/chatWindowBody.zod.ts) | Presente solo nel candidato |
| [`packages/api-client/src/generated/model/index.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/generated/model/index.ts) | Diverso |

## Laboratorio · 26

Separare da runtime e rilascio. Riutilizzare solo con perimetro di valutazione ammesso. B04, B14.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/config/intelligence/lab/dialogue-synthetic-v1.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/dialogue-synthetic-v1.json) | Presente solo nel candidato |
| [`apps/backend/config/intelligence/lab/lab-lfm-v1.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/lab-lfm-v1.json) | Presente solo nel candidato |
| [`apps/backend/config/intelligence/lab/lab-luna-v1.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/lab-luna-v1.json) | Presente solo nel candidato |
| [`apps/backend/config/intelligence/lab/lab-qwen-v1.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/lab-qwen-v1.json) | Presente solo nel candidato |
| [`apps/backend/config/intelligence/lab/lab-terra-v1.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/lab-terra-v1.json) | Presente solo nel candidato |
| [`apps/backend/config/intelligence/lab/weights.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/config/intelligence/lab/weights.json) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/__init__.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/__init__.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/__main__.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/__main__.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/compare.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/compare.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/conversation.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/conversation.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/deep.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/deep.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/deep_cases.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/deep_cases.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/deep_review.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/deep_review.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/deep_specialists.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/deep_specialists.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/dispatch.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/dispatch.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/dispatch_cases.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/dispatch_cases.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/dispatch_native.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/dispatch_native.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/dispatch_review.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/dispatch_review.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/economics.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/economics.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/hardware.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/hardware.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/ledger.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/ledger.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/live.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/live.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/retrieval.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/retrieval.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/routes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/routes.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/scenarios.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/scenarios.py) | Presente solo nel candidato |
| [`apps/backend/tooling/ai_lab/transports.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tooling/ai_lab/transports.py) | Presente solo nel candidato |

## Prove e registro · 25

Leggere le asserzioni e riconciliare il registro nello stesso cambio del comportamento. B00, B14.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/tests/integration/auth/test_google_account_grant_session.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/auth/test_google_account_grant_session.py) | Diverso |
| [`apps/backend/tests/integration/database/test_absolute_window_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_absolute_window_catalog.py) | Diverso |
| [`apps/backend/tests/integration/database/test_current_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_current_catalog.py) | Diverso |
| [`apps/backend/tests/integration/database/test_database_current_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_database_current_catalog.py) | Diverso |
| [`apps/backend/tests/integration/database/test_home_chat.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_home_chat.py) | Presente solo nel candidato |
| [`apps/backend/tests/integration/database/test_migrations.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_migrations.py) | Diverso |
| [`apps/backend/tests/integration/database/test_recurrence_reminder_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_recurrence_reminder_catalog.py) | Diverso |
| [`apps/backend/tests/integration/database/test_session_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_session_catalog.py) | Diverso |
| [`apps/backend/tests/integration/database/test_temporal_constraint_catalog.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/integration/database/test_temporal_constraint_catalog.py) | Diverso |
| [`apps/backend/tests/test_candidate_solver.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/test_candidate_solver.py) | Diverso |
| [`apps/backend/tests/test_postgres_harness_cleanup.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/test_postgres_harness_cleanup.py) | Diverso |
| [`apps/backend/tests/test_uat_tunnel_config.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/test_uat_tunnel_config.py) | Diverso |
| [`apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_dialogue_lab.py) | Presente solo nel candidato |
| [`apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_dialogue_routing.py) | Presente solo nel candidato |
| [`apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_dialogue_turn.py) | Presente solo nel candidato |
| [`apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_home_dialogue.py) | Presente solo nel candidato |
| [`apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/modules/intelligence/test_model_access_runtime.py) | Diverso |
| [`apps/backend/tests/unit/test_provider_transport_boundaries.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/tests/unit/test_provider_transport_boundaries.py) | Diverso |
| [`apps/web/e2e/auth/event-create-read.spec.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/event-create-read.spec.ts) | Diverso |
| [`apps/web/e2e/auth/home-chat.spec.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/home-chat.spec.ts) | Presente solo nel candidato |
| [`apps/web/e2e/auth/temporal-runtime-foundation.spec.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/auth/temporal-runtime-foundation.spec.ts) | Diverso |
| [`apps/web/e2e/home-structure.spec.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/e2e/home-structure.spec.ts) | Diverso |
| [`apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/chat-transport.test.ts) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/home-page.test.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/home-page.test.tsx) | Diverso |
| [`docs/development/test-case-registry.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/test-case-registry.json) | Diverso |

## Persistenza e versioni · 17

Confrontare schema, migratore, lettori e privilegi prima del trasferimento. B00, B05, B08.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/migrations/versions/20261220_203_home_chat.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_203_home_chat.py) | Presente solo nel candidato |
| [`apps/backend/migrations/versions/20261220_204_chat_attempts.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261220_204_chat_attempts.py) | Presente solo nel candidato |
| [`apps/backend/migrations/versions/20261221_205_home_knowledge.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261221_205_home_knowledge.py) | Presente solo nel candidato |
| [`apps/backend/migrations/versions/20261222_206_chat_actions.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261222_206_chat_actions.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/platform/database/mappings/__init__.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/database/mappings/__init__.py) | Diverso |
| [`apps/backend/src/dante/platform/database/mappings/activity.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/database/mappings/activity.py) | Diverso |
| [`apps/backend/src/dante/platform/database/mappings/application_context.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/database/mappings/application_context.py) | Diverso |
| [`apps/backend/src/dante/platform/database/mappings/chat.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/database/mappings/chat.py) | Presente solo nel candidato |
| [`docs/database/README.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/README.md) | Diverso |
| [`docs/database/dictionary/schema/scope-v1.schema.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/schema/scope-v1.schema.json) | Diverso |
| [`docs/database/dictionary/scope.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/scope.json) | Diverso |
| [`docs/database/dictionary/tables/account_application_context.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/account_application_context.json) | Diverso |
| [`docs/database/dictionary/tables/activity_intention.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/activity_intention.json) | Diverso |
| [`docs/database/dictionary/tables/activity_preference.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/activity_preference.json) | Presente solo nel candidato |
| [`docs/database/dictionary/tables/chat_attempt.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/chat_attempt.json) | Presente solo nel candidato |
| [`docs/database/dictionary/tables/chat_conversation.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/chat_conversation.json) | Presente solo nel candidato |
| [`docs/database/dictionary/tables/chat_turn.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/database/dictionary/tables/chat_turn.json) | Presente solo nel candidato |

## Documentazione applicativa · 13

Conciliare con fonti vive. Non sovrascrivere stato o procedure di main. B00, B14.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`docs/ROADMAP.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/ROADMAP.md) | Diverso |
| [`docs/architecture/README.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/README.md) | Diverso |
| [`docs/architecture/ai-context-runtime-boundaries.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/ai-context-runtime-boundaries.md) | Diverso |
| [`docs/architecture/dante-ai-implementation-baseline-final.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md) | Diverso |
| [`docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md) | Diverso |
| [`docs/architecture/temporal-api.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/temporal-api.md) | Diverso |
| [`docs/decisions/ADR-005-ai-gateway.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/decisions/ADR-005-ai-gateway.md) | Diverso |
| [`docs/development/branching-and-environments.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/development/branching-and-environments.md) | Diverso |
| [`docs/frontend/home/chat.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/frontend/home/chat.md) | Presente solo nel candidato |
| [`docs/workstreams/README.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/workstreams/README.md) | Diverso |
| [`docs/workstreams/ai-architecture.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/workstreams/ai-architecture.md) | Diverso |
| [`docs/workstreams/ai-implementation.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/workstreams/ai-implementation.md) | Diverso |
| [`docs/workstreams/phase-1-access-settings.md`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/workstreams/phase-1-access-settings.md) | Diverso |

## Chat backend · 20

Riutilizzare il servizio presente o portare la funzione con le proprie dipendenze verificate. B02, B03, B07, B11.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/src/dante/modules/chat/__init__.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/__init__.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/actions.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/actions.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/api.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/api.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/ask.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ask.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/calendar_changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/calendar_changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/change_basis.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/change_basis.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/context.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/context.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/contracts.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/contracts.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/history.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/history.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/ledger.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/plan_changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/plan_changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/planner.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/planner.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/preferences.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/preferences.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/recording_changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/recording_changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/series_changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/series_changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/service.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/service.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/temporal_gateway.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/temporal_gateway.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/timeline_checks.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/timeline_checks.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/chat/week.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/week.py) | Presente solo nel candidato |

## Intelligence · 20

Preservare porte, profili e controlli. Qualificare gli adattatori separatamente. B01, B03, B04.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/chat.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/chat.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_http.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_http.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_interactions.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_interactions.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_responses.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_responses.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/provider_http.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/attempts.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/attempts.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/change_intent.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/change_intent.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/conversation.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/conversation.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/dialogue.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dialogue.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/dispatch.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dispatch.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/intent.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/intent.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/model_access.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/model_access.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/application/strategy.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/strategy.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/timeline_intent.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/timeline_intent.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/application/week_intent.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/week_intent.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/intelligence/contracts/model_access.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/model_access.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/ports/model_access.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/ports/model_access.py) | Diverso |
| [`apps/backend/src/dante/modules/intelligence/route_config.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/route_config.py) | Diverso |

## Temporal · 6

Verificare il proprietario, le transazioni e il dominio. Nessun bypass da chat. B06, B11.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/src/dante/modules/temporal/execution_window.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/execution_window.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/temporal/personal_changes.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/personal_changes.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/temporal/personal_plan.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/personal_plan.py) | Presente solo nel candidato |
| [`apps/backend/src/dante/modules/temporal/session_panel_api.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/session_panel_api.py) | Diverso |
| [`apps/backend/src/dante/modules/temporal/session_runtime.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/session_runtime.py) | Diverso |
| [`apps/backend/src/dante/modules/temporal/week_solver.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/temporal/week_solver.py) | Presente solo nel candidato |

## Composizione e sessioni · 6

Controllare bootstrap, identità, errori e avvio in ambiente ammesso. B01, B02, B05.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/backend/src/dante/auth/dependencies.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/auth/dependencies.py) | Diverso |
| [`apps/backend/src/dante/auth/provider_flow.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/auth/provider_flow.py) | Diverso |
| [`apps/backend/src/dante/bootstrap/app.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/bootstrap/app.py) | Diverso |
| [`apps/backend/src/dante/bootstrap/intelligence.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/bootstrap/intelligence.py) | Diverso |
| [`apps/backend/src/dante/bootstrap/lifespan.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/bootstrap/lifespan.py) | Diverso |
| [`apps/backend/src/dante/platform/http/problem.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/platform/http/problem.py) | Diverso |

## Superficie e dipendenze · 16

Raccordare con la Home e le versioni del workspace. Risolvere il lockfile dal package manager. B02, B07.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`apps/web/package.json`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/package.json) | Diverso |
| [`apps/web/src/features/home/ui/ai-surface/ai-surface.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) | Diverso |
| [`apps/web/src/features/home/ui/ai-surface/chat.css`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/chat.css) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/composer.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/composer.tsx) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/controls.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/controls.tsx) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/conversation.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/conversation.tsx) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/markdown.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/markdown.tsx) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/reading.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/reading.ts) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/remote.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/remote.ts) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/surface-types.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/surface-types.ts) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/ai-surface/thread.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/ai-surface/thread.tsx) | Presente solo nel candidato |
| [`apps/web/src/features/home/ui/home-page.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/home-page.tsx) | Diverso |
| [`apps/web/src/features/home/ui/home-shell.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/features/home/ui/home-shell.tsx) | Diverso |
| [`apps/web/src/routes/_app.home.tsx`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/web/src/routes/_app.home.tsx) | Diverso |
| [`packages/api-client/src/index.ts`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/packages/api-client/src/index.ts) | Diverso |
| [`pnpm-lock.yaml`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/pnpm-lock.yaml) | Diverso |

## Ambiente ed esercizio · 8

Esaminare solo per il contesto di esecuzione. Nessuna distribuzione o modifica implicita di ambienti. B00, B14.

| Percorso sul candidato | Rapporto con main |
|---|---|
| [`infra/compose/prod-local.yaml`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/infra/compose/prod-local.yaml) | Presente solo nel candidato |
| [`infra/compose/uat-chat.yaml`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/infra/compose/uat-chat.yaml) | Presente solo nel candidato |
| [`infra/uat/check_runtime.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/infra/uat/check_runtime.py) | Diverso |
| [`infra/uat/databases.sh`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/infra/uat/databases.sh) | Presente solo nel candidato |
| [`infra/uat/runtime.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/infra/uat/runtime.py) | Diverso |
| [`tooling/run-access-auth-stack.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/tooling/run-access-auth-stack.py) | Diverso |
| [`tooling/testing/cleanup_postgres.py`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/tooling/testing/cleanup_postgres.py) | Presente solo nel candidato |
| [`tooling/uat.sh`](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/tooling/uat.sh) | Diverso |
