import { Injectable, Logger, OnApplicationBootstrap } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { readFile } from 'fs/promises';
import { resolve } from 'path';
import { ApplicationArtifactsRepository } from './application-artifacts.repository';
import { CasesRepository } from './cases.repository';
import type { ApplicationExportRecord } from './entities/application-export.entity';
import type { ApplicationMaterialFile } from './entities/application-material-file.entity';
import type { VisaCaseRecord } from './entities/visa-case.entity';

@Injectable()
export class LegacyApplicationImportService implements OnApplicationBootstrap {
  private readonly logger = new Logger(LegacyApplicationImportService.name);
  private readonly storageRoot: string;

  constructor(
    config: ConfigService,
    private readonly cases: CasesRepository,
    private readonly artifacts: ApplicationArtifactsRepository,
  ) {
    this.storageRoot = resolve(
      config.get<string>('APPLICATION_STORAGE_DIR')?.trim() ||
        resolve(process.cwd(), 'data', 'application-files'),
    );
  }

  async onApplicationBootstrap() {
    const legacyCases = await this.readJson<
      Array<Partial<VisaCaseRecord> & { id: string }>
    >('cases.json', []);
    const imported = await this.cases.importLegacy(legacyCases);
    const metadata = await this.readJson<{
      files?: ApplicationMaterialFile[];
      exports?: ApplicationExportRecord[];
    }>('metadata.json', {});
    await this.artifacts.importFiles(metadata.files ?? []);
    await this.artifacts.importExports(metadata.exports ?? []);
    if (imported || metadata.files?.length || metadata.exports?.length) {
      this.logger.log(
        `Legacy application import complete: ${imported} cases, ${metadata.files?.length ?? 0} file records, ${metadata.exports?.length ?? 0} export records checked.`,
      );
    }
  }

  private async readJson<T>(name: string, fallback: T): Promise<T> {
    try {
      return JSON.parse(
        await readFile(resolve(this.storageRoot, name), 'utf8'),
      ) as T;
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') return fallback;
      this.logger.error(`Could not import legacy ${name}.`, error);
      throw error;
    }
  }
}
