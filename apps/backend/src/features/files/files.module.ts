import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { FilesController } from './files.controller';
import { FilesService } from './files.service';
import { FileEntity } from './entities/file.entity';
import { JobsModule } from '../jobs/jobs.module';
import type { StorageService } from './storage/storage.interface';
import { LocalStorageService } from './storage/local-storage.service';
import { S3StorageService } from './storage/s3-storage.service';

@Module({
  imports: [
    TypeOrmModule.forFeature([FileEntity]),
    JobsModule, // 导入作业模块
  ],
  controllers: [FilesController],
  providers: [
    FilesService,
    {
      provide: 'STORAGE_SERVICE',
      useClass: process.env.STORAGE_TYPE === 's3' ? S3StorageService : LocalStorageService,
    },
  ],
  exports: [FilesService],
})
export class FilesModule {}
