export interface StorageService {
  upload(file: Express.Multer.File, filename: string): Promise<string>;
  download(storagePath: string): Promise<Buffer>;
  delete(storagePath: string): Promise<void>;
  getUrl(storagePath: string): string;
}