import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello() {
    return {
      name: 'UKImmigrationCompass BFF',
      status: 'running',
      upstream: process.env.PYTHON_BACKEND_URL ?? 'http://localhost:8000',
    };
  }
}
