import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { OpenAIEmbeddings } from '@langchain/openai';
import { OllamaEmbeddings } from '@langchain/ollama';
import { Embeddings } from '@langchain/core/embeddings';
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector';

@Injectable()
export class RagVectorService implements OnModuleInit {
  private readonly logger = new Logger(RagVectorService.name);
  private embeddings: Embeddings;

  constructor(private configService: ConfigService) {}

  onModuleInit() {
    const provider = this.configService.get<string>('EMBEDDING_PROVIDER');
    const modelName = this.configService.get<string>('AI_EMBEDDING_MODEL');
    const baseURL = this.configService.get<string>('EMBEDDING_BASE_URL');

    this.logger.log(`Initializing Embeddings: ${provider} / ${modelName}`);

    if (provider === 'ollama') {
      this.embeddings = new OllamaEmbeddings({
        baseUrl: baseURL || 'http://localhost:11434',
        model: modelName || 'nomic-embed-text',
      });
    } else {
      // Default to OpenAI
      this.embeddings = new OpenAIEmbeddings({
        openAIApiKey: this.configService.get<string>('OPENAI_API_KEY'),
        modelName: modelName || 'text-embedding-3-small',
        configuration: {
          baseURL: baseURL, // Optional for OpenAI compatible
        },
      });
    }
  }

  getEmbeddings(): Embeddings {
    return this.embeddings;
  }

  // 使用 PGVector (PostgreSQL + pgvector)
  async getVectorStore(collectionName: string = 'documents') {
    const dbUrl = this.configService.get<string>('DATABASE_URL');
    
    const vectorStore = await PGVectorStore.initialize(
      this.embeddings,
      {
        postgresConnectionOptions: {
          connectionString: dbUrl,
        },
        tableName: collectionName,
        columns: {
          idColumnName: 'id',
          vectorColumnName: 'vector',
          contentColumnName: 'content',
          metadataColumnName: 'metadata',
        },
      }
    );
    
    return vectorStore;
  }

  async addDocuments(documents: any[], collectionName: string = 'documents') {
    this.logger.log(`Adding ${documents.length} documents to ${collectionName}`);
    const vectorStore = await this.getVectorStore(collectionName);
    await vectorStore.addDocuments(documents);
    this.logger.log(`Successfully added documents to ${collectionName}`);
  }
}
