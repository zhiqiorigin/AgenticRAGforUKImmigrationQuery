import { Injectable } from '@nestjs/common';
import { StorageService } from './storage.interface';
// import { S3Client, PutObjectCommand, GetObjectCommand, DeleteObjectCommand } from '@aws-sdk/client-s3';

@Injectable()
export class S3StorageService implements StorageService {
  // private s3Client = new S3Client({
  //   region: process.env.AWS_REGION,
  //   credentials: {
  //     accessKeyId: process.env.AWS_ACCESS_KEY_ID!,
  //     secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY!,
  //   },
  // });
  // private bucketName = process.env.AWS_S3_BUCKET!;

  async upload(file: Express.Multer.File, filename: string): Promise<string> {
    // 示例：实际实现需要AWS SDK
    // const command = new PutObjectCommand({
    //   Bucket: this.bucketName,
    //   Key: filename,
    //   Body: file.buffer,
    //   ContentType: file.mimetype,
    // });
    // await this.s3Client.send(command);
    // return `s3://${this.bucketName}/${filename}`;

    throw new Error('S3 storage not implemented yet. Install @aws-sdk/client-s3 and configure.');
  }

  async download(storagePath: string): Promise<Buffer> {
    // const key = storagePath.replace(`s3://${this.bucketName}/`, '');
    // const command = new GetObjectCommand({ Bucket: this.bucketName, Key: key });
    // const response = await this.s3Client.send(command);
    // return response.Body.transformToByteArray();

    throw new Error('S3 storage not implemented yet.');
  }

  async delete(storagePath: string): Promise<void> {
    // const key = storagePath.replace(`s3://${this.bucketName}/`, '');
    // const command = new DeleteObjectCommand({ Bucket: this.bucketName, Key: key });
    // await this.s3Client.send(command);

    throw new Error('S3 storage not implemented yet.');
  }

  getUrl(storagePath: string): string {
    // const key = storagePath.replace(`s3://${this.bucketName}/`, '');
    // return `https://${this.bucketName}.s3.${process.env.AWS_REGION}.amazonaws.com/${key}`;
    return storagePath; // 占位
  }
}