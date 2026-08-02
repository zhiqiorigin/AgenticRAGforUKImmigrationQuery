import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AuthModule } from '../auth/auth.module';
import { ApplicationFilesController } from './application-files.controller';
import { ApplicationFilesService } from './application-files.service';
import { ApplicationMalwareScannerService } from './application-malware-scanner.service';
import { CasesController } from './cases.controller';
import { CasesService } from './cases.service';
import { CasesRepository } from './cases.repository';
import { ApplicationArtifactsRepository } from './application-artifacts.repository';
import { VisaCaseRecord } from './entities/visa-case.entity';
import { ApplicationWorkflowVersionRecord } from './entities/application-workflow-version.entity';
import { ApplicationMaterialFileRecord } from './entities/application-material-file.entity';
import { ApplicationExportRecordEntity } from './entities/application-export.entity';
import { LegacyApplicationImportService } from './legacy-application-import.service';
import { ApplicationProposalsController } from './application-proposals.controller';
import { ApplicationProposalsService } from './application-proposals.service';
import {
  ApplicationProposalApplyResultRecord,
  ApplicationProposalChangeRecord,
  ApplicationProposalRecord,
} from './entities/application-proposal.entity';
import {
  ApplicationActionReceiptRecord,
  ApplicationAuditOutboxRecord,
} from './entities/application-action-receipt.entity';

@Module({
  imports: [
    AuthModule,
    TypeOrmModule.forFeature([
      VisaCaseRecord,
      ApplicationWorkflowVersionRecord,
      ApplicationMaterialFileRecord,
      ApplicationExportRecordEntity,
      ApplicationProposalRecord,
      ApplicationProposalChangeRecord,
      ApplicationProposalApplyResultRecord,
      ApplicationActionReceiptRecord,
      ApplicationAuditOutboxRecord,
    ]),
  ],
  controllers: [
    CasesController,
    ApplicationFilesController,
    ApplicationProposalsController,
  ],
  providers: [
    CasesService,
    ApplicationFilesService,
    ApplicationMalwareScannerService,
    CasesRepository,
    ApplicationArtifactsRepository,
    LegacyApplicationImportService,
    ApplicationProposalsService,
  ],
  exports: [
    CasesService,
    ApplicationFilesService,
    ApplicationProposalsService,
  ],
})
export class CasesModule {}
