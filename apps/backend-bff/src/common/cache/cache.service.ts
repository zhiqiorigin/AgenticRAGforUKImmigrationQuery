import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { LRUCache } from 'lru-cache';

export interface CacheStats {
  hits: number;
  misses: number;
  sets: number;
  evictions: number;
  size: number;
  maxSize: number;
}

@Injectable()
export class CacheService {
  private readonly logger = new Logger(CacheService.name);

  private readonly cache: LRUCache<string, any> | null;
  private hits = 0;
  private misses = 0;
  private sets = 0;
  private evictions = 0;

  constructor(private readonly config: ConfigService) {
    const enabled = this.readBoolean(
      this.config.get<string>('CACHE_ENABLED'),
      true,
    );

    if (!enabled) {
      this.cache = null;
      this.logger.log('Cache disabled via CACHE_ENABLED');
      return;
    }

    const maxEntries = this.readPositiveNumber(
      this.config.get<string>('CACHE_MAX_ENTRIES'),
      1000,
    );
    const defaultTtlMs = this.readPositiveNumber(
      this.config.get<string>('CACHE_DEFAULT_TTL_MS'),
      300_000,
    );

    this.cache = new LRUCache<string, any>({
      max: maxEntries,
      ttl: defaultTtlMs,
      updateAgeOnGet: true,
    });

    this.logger.log(
      `Cache enabled — max=${maxEntries} entries, ttl=${defaultTtlMs}ms`,
    );
  }

  /** Retrieve a cached value. Returns undefined on miss or when disabled. */
  get<T = unknown>(key: string): T | undefined {
    if (!this.cache) return undefined;

    const value = this.cache.get(key) as T | undefined;
    if (value !== undefined) {
      this.hits++;
      return value;
    }
    this.misses++;
    return undefined;
  }

  /** Store a value with an optional per-entry TTL override. */
  set<T = unknown>(key: string, value: T, ttlMs?: number): void {
    if (!this.cache) return;

    const disposed = this.cache.set(key, value, { ttl: ttlMs });
    this.sets++;
    if (disposed) {
      this.evictions++;
    }
  }

  /** Remove all keys that start with the given prefix. */
  del(prefix: string): void {
    if (!this.cache) return;

    for (const key of this.keys()) {
      if (key.startsWith(prefix)) {
        this.cache.delete(key);
      }
    }
  }

  /** Remove all cached entries. */
  clear(): void {
    this.cache?.clear();
    this.hits = 0;
    this.misses = 0;
    this.sets = 0;
    this.evictions = 0;
  }

  /** Return current cache statistics. */
  stats(): CacheStats {
    return {
      hits: this.hits,
      misses: this.misses,
      sets: this.sets,
      evictions: this.evictions,
      size: this.cache?.size ?? 0,
      maxSize: (this.cache?.max as number) ?? 0,
    };
  }

  /** List all keys currently in the cache. */
  keys(): string[] {
    if (!this.cache) return [];
    return [...this.cache.keys()];
  }

  /** Whether the cache is enabled. */
  get enabled(): boolean {
    return this.cache !== null;
  }

  private readBoolean(value: string | undefined, fallback: boolean): boolean {
    if (value === undefined) return fallback;
    return ['1', 'true', 'yes', 'on'].includes(value.trim().toLowerCase());
  }

  private readPositiveNumber(
    value: string | undefined,
    fallback: number,
  ): number {
    const num = Number(value);
    return Number.isFinite(num) && num > 0 ? num : fallback;
  }
}
