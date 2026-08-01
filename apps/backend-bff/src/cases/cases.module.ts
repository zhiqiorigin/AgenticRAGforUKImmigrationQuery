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

@Module({
  imports: [
    AuthModule,
    TypeOrmModule.forFeature([
      VisaCaseRecord,
      ApplicationWorkflowVersionRecord,
      ApplicationMaterialFileRecord,
      ApplicationExportRecordEntity,
    ]),
  ],
  controllers: [CasesController, ApplicationFilesController],
  providers: [
    CasesService,
    ApplicationFilesService,
    ApplicationMalwareScannerService,
    CasesRepository,
    ApplicationArtifactsRepository,
    LegacyApplicationImportService,
  ],
  exports: [CasesService, ApplicationFilesService],
})
export class CasesModule {}
