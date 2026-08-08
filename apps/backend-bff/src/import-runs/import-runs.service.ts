import { Injectable } from '@nestjs/common';
import { CacheService } from '../common/cache';
import { PythonBackendClient } from '../python/python-backend.client';
import { ImportRunListQueryDto } from './dto/import-run-list-query.dto';

const IMPORT_RUNS_TTL_MS = 5 * 60 * 1000; // 5 min

@Injectable()
export class ImportRunsService {
  constructor(
    private readonly pythonBackend: PythonBackendClient,
    private readonly cache: CacheService,
  ) {}

  list(query: ImportRunListQueryDto = {}) {
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const cacheKey = `import-runs:${offset}:${limit}`;

    const cached = this.cache.get(cacheKey);
    if (cached) return cached;

    const promise = this.pythonBackend.get('/api/import-runs', {
      skip: offset,
      limit,
    });

    // Cache the promise so concurrent requests share the same in-flight call
    this.cache.set(cacheKey, promise, IMPORT_RUNS_TTL_MS);
    return promise;
  }
}
