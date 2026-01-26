import { Injectable } from '@nestjs/common';
import { StorageService } from './storage.interface';
import * as fs from 'fs/promises';
import * as path from 'path';

@Injectable()
export class LocalStorageService implements StorageService {
  private readonly uploadDir = path.join(process.cwd(), 'uploads');

  constructor() {
    this.ensureUploadDir();
  }

  private async ensureUploadDir() {
    try {
      await fs.access(this.uploadDir);
    } catch {
      await fs.mkdir(this.uploadDir, { recursive: true });
    }
  }

  async upload(file: Express.Multer.File, key: string): Promise<string> {
    const storagePath = path.join(this.uploadDir, key);
    
    // 确保存储路径的父目录存在 (支持 user_id/kb_id/.. 结构)
    await fs.mkdir(path.dirname(storagePath), { recursive: true });

    await fs.writeFile(storagePath, file.buffer);
    return storagePath;
  }

  async download(storagePath: string): Promise<Buffer> {
    return fs.readFile(storagePath);
  }

  async delete(storagePath: string): Promise<void> {
    try {
      await fs.unlink(storagePath);
    } catch (error) {
      // 忽略不存在的文件
    }
  }

  getUrl(storagePath: string): string {
    // 本地存储返回相对路径或绝对路径
    return storagePath;
  }
}