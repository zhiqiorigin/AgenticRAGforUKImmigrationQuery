import { Injectable } from '@nestjs/common';
import { PythonBackendClient } from '../python/python-backend.client';
import { ImportRunListQueryDto } from './dto/import-run-list-query.dto';

@Injectable()
export class ImportRunsService {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  list(query: ImportRunListQueryDto = {}) {
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;

    return this.pythonBackend.get('/api/import-runs', {
      skip: offset,
      limit,
    });
  }
}
