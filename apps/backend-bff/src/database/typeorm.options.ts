import type { ConfigService } from '@nestjs/config';
import type { PostgresConnectionOptions } from 'typeorm/driver/postgres/PostgresConnectionOptions';
import { ApplicationExportRecordEntity } from '../cases/entities/application-export.entity';
import { ApplicationMaterialFileRecord } from '../cases/entities/application-material-file.entity';
import { ApplicationWorkflowVersionRecord } from '../cases/entities/application-workflow-version.entity';
import { VisaCaseRecord } from '../cases/entities/visa-case.entity';
import {
  ConversationMessageRecord,
  ConversationRecordEntity,
} from '../conversations/entities/conversation.entity';
import { CreateApplicationPersistence1785189000000 } from './migrations/1785189000000-CreateApplicationPersistence';
import { CreateConversationPersistence1785507600000 } from './migrations/1785507600000-CreateConversationPersistence';
import {
  ApplicationProposalApplyResultRecord,
  ApplicationProposalChangeRecord,
  ApplicationProposalRecord,
} from '../cases/entities/application-proposal.entity';
import {
  ApplicationActionReceiptRecord,
  ApplicationAuditOutboxRecord,
} from '../cases/entities/application-action-receipt.entity';
import { CreateApplicationProposalWorkflow1785594000000 } from './migrations/1785594000000-CreateApplicationProposalWorkflow';
import { AddConversationManagement1785680400000 } from './migrations/1785680400000-AddConversationManagement';
import { AddConversationImageAttachments1785766800000 } from './migrations/1785766800000-AddConversationImageAttachments';
import {
  AgentRunRecord,
  DurableAuditLogRecord,
  LlmUsageRecord,
  ProductEventRecord,
} from '../monitoring/entities/observability.entity';
import { CreateObservabilityMonitoring1785853200000 } from './migrations/1785853200000-CreateObservabilityMonitoring';
import { CreateChatImageRecords1785900000000 } from './migrations/1785900000000-CreateChatImageRecords';
import { ChatImageRecordEntity } from '../chat/entities/chat-image.entity';

const entities = [
  VisaCaseRecord,
  ApplicationWorkflowVersionRecord,
  ApplicationMaterialFileRecord,
  ApplicationExportRecordEntity,
  ConversationRecordEntity,
  ConversationMessageRecord,
  ApplicationProposalRecord,
  ApplicationProposalChangeRecord,
  ApplicationProposalApplyResultRecord,
  ApplicationActionReceiptRecord,
  ApplicationAuditOutboxRecord,
  AgentRunRecord,
  LlmUsageRecord,
  ProductEventRecord,
  DurableAuditLogRecord,
  ChatImageRecordEntity,
];

const migrations = [
  CreateApplicationPersistence1785189000000,
  CreateConversationPersistence1785507600000,
  CreateApplicationProposalWorkflow1785594000000,
  AddConversationManagement1785680400000,
  AddConversationImageAttachments1785766800000,
  CreateObservabilityMonitoring1785853200000,
  CreateChatImageRecords1785900000000,
];

export function databaseOptions(
  get: (key: string) => string | undefined,
): PostgresConnectionOptions {
  const url = get('DATABASE_URL')?.trim();
  if (!url) {
    throw new Error(
      'DATABASE_URL is required. Example: postgres://postgres:postgres@localhost:5432/memora_db',
    );
  }

  return {
    type: 'postgres',
    url,
    entities,
    migrations,
    synchronize: false,
    migrationsRun: true,
    ssl:
      get('DATABASE_SSL') === 'true'
        ? {
            rejectUnauthorized:
              get('DATABASE_SSL_REJECT_UNAUTHORIZED') !== 'false',
          }
        : false,
  };
}

export function nestDatabaseOptions(config: ConfigService) {
  return databaseOptions((key) => config.get<string>(key));
}
