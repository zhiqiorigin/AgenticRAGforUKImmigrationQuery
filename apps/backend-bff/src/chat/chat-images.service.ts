import {
  BadRequestException,
  Injectable,
  NotFoundException,
  PayloadTooLargeException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { createHash, randomUUID } from 'crypto';
import { createReadStream, existsSync } from 'fs';
import { mkdir, readFile, stat, unlink, writeFile } from 'fs/promises';
import { resolve, sep } from 'path';
import { Repository } from 'typeorm';
import { InjectRepository } from '@nestjs/typeorm';
import { ChatImageRecordEntity } from './entities/chat-image.entity';

const MAX_FILE_BYTES = 4 * 1024 * 1024; // 4 MB
const MAX_FILE_BYTES_STR = '4 MB';
const SUPPORTED_MIME = new Set(['image/jpeg', 'image/png', 'image/webp']);

type StoredImage = {
  fileId: string;
  url: string;
  originalName: string;
  mimeType: string;
  size: number;
  width: number | null;
  height: number | null;
};

@Injectable()
export class ChatImagesService {
  private readonly storageRoot: string;

  constructor(
    @InjectRepository(ChatImageRecordEntity)
    private readonly imageRepo: Repository<ChatImageRecordEntity>,
    private readonly config: ConfigService,
  ) {
    this.storageRoot = resolve(
      this.config.get<string>('CHAT_IMAGE_STORAGE_DIR')?.trim() ||
        resolve(process.cwd(), 'data', 'chat-images'),
    );
  }

  // ── Public API ──────────────────────────────────────────────────────────

  /** Save an uploaded image to disk and create a database record. */
  async upload(
    userId: string,
    file: Express.Multer.File,
  ): Promise<StoredImage> {
    this.assertSize(file.size);
    this.assertMime(file);

    const buffer = file.buffer ?? (await this.readUploadBuffer(file.path));
    const magic = this.detectFileType(buffer);
    if (!magic) {
      throw new BadRequestException(
        'Only JPEG, PNG, and WebP images are accepted.',
      );
    }
    if (
      magic.mimeType !== file.mimetype &&
      file.mimetype !== 'application/octet-stream'
    ) {
      throw new BadRequestException(
        `The file content (${magic.mimeType}) does not match the declared type.`,
      );
    }

    const id = randomUUID();
    const ext = magic.extension;
    const storedName = this.storedPath(userId, id, ext);
    const absolutePath = this.resolveFile(storedName);
    const sha256 = createHash('sha256').update(buffer).digest('hex');

    await mkdir(resolve(absolutePath, '..'), { recursive: true });
    await writeFile(absolutePath, buffer, { flag: 'wx' });

    const record = this.imageRepo.create({
      id,
      userId,
      originalName: file.originalname.slice(0, 180),
      storedName,
      mimeType: magic.mimeType,
      size: String(buffer.length),
      width: null,
      height: null,
      sha256,
    });
    await this.imageRepo.save(record);

    return this.toStoredImage(record);
  }

  /** Read an image once for an agent request, with ownership enforced. */
  async loadForAgent(
    fileId: string,
    userId: string,
  ): Promise<{
    image: StoredImage;
    buffer: Buffer;
  }> {
    const record = await this.findOwnedRecord(fileId, userId);
    const path = this.resolveFile(record.storedName);
    await this.assertFileExists(path);
    return { image: this.toStoredImage(record), buffer: await readFile(path) };
  }

  /** Get image metadata + file path for streaming. */
  async getDownload(fileId: string, userId: string) {
    const record = await this.findOwnedRecord(fileId, userId);
    const path = this.resolveFile(record.storedName);
    await this.assertFileExists(path);
    return {
      record,
      path,
      stream: createReadStream(path),
    };
  }

  /** Delete an image record + file. */
  async delete(fileId: string, userId: string): Promise<void> {
    const record = await this.findOwnedRecord(fileId, userId);
    const path = this.resolveFile(record.storedName);
    if (existsSync(path)) await unlink(path);
    await this.imageRepo.remove(record);
  }

  // ── Helpers ─────────────────────────────────────────────────────────────

  private async findOwnedRecord(
    fileId: string,
    userId: string,
  ): Promise<ChatImageRecordEntity> {
    const record = await this.imageRepo.findOneBy({ id: fileId, userId });
    if (!record) throw new NotFoundException('Image not found.');
    return record;
  }

  private storedPath(userId: string, id: string, ext: string): string {
    const prefix = userId.slice(0, 2);
    // Store RELATIVE path (consistent with application-files.service.ts)
    return `${prefix}/${userId}/${id}${ext}`;
  }

  private resolveFile(storedName: string): string {
    const segments = storedName.replace(/\\/g, '/').split('/');
    const target = resolve(this.storageRoot, ...segments);
    const root = this.storageRoot.endsWith(sep)
      ? this.storageRoot
      : `${this.storageRoot}${sep}`;
    if (target !== this.storageRoot && !target.startsWith(root)) {
      throw new NotFoundException('Image not found.');
    }
    return target;
  }

  private async assertFileExists(path: string): Promise<void> {
    try {
      await stat(path);
    } catch {
      throw new NotFoundException('Image file not found on disk.');
    }
  }

  private assertSize(size: number): void {
    if (size > MAX_FILE_BYTES) {
      throw new PayloadTooLargeException(
        `Image exceeds the ${MAX_FILE_BYTES_STR} limit.`,
      );
    }
  }

  private assertMime(file: Express.Multer.File): void {
    if (!SUPPORTED_MIME.has(file.mimetype)) {
      throw new BadRequestException(
        'Only JPEG, PNG, and WebP images are accepted.',
      );
    }
  }

  private async readUploadBuffer(path?: string): Promise<Buffer> {
    if (path) {
      try {
        return await readFile(path);
      } catch {
        throw new BadRequestException('Could not read the uploaded file.');
      }
    }
    throw new BadRequestException('No file data received.');
  }

  private detectFileType(buffer: Buffer) {
    if (
      buffer.length >= 3 &&
      buffer[0] === 0xff &&
      buffer[1] === 0xd8 &&
      buffer[2] === 0xff
    ) {
      return { mimeType: 'image/jpeg', extension: '.jpg' };
    }
    if (
      buffer.length >= 8 &&
      buffer
        .subarray(0, 8)
        .equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
    ) {
      return { mimeType: 'image/png', extension: '.png' };
    }
    if (
      buffer.length >= 12 &&
      buffer.subarray(0, 4).toString('ascii') === 'RIFF' &&
      buffer.subarray(8, 12).toString('ascii') === 'WEBP'
    ) {
      return { mimeType: 'image/webp', extension: '.webp' };
    }
    return undefined;
  }

  private toStoredImage(record: ChatImageRecordEntity): StoredImage {
    return {
      fileId: record.id,
      url: `/api/chat/images/${record.id}`,
      originalName: record.originalName,
      mimeType: record.mimeType,
      size: Number(record.size),
      width: record.width,
      height: record.height,
    };
  }
}
