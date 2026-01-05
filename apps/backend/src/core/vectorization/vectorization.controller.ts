import { Controller, Get, Query } from '@nestjs/common';
import { VectorizationService } from './vectorization.service';

@Controller('vectorization')
export class VectorizationController {
  constructor(private readonly vectorizationService: VectorizationService) {}

  /**
   * 获取向量库信息
   * @param collectionName 向量集合名称 (即 KnowledgeBase 的 vectorNamespace)
   */
  @Get('storeInfo')
  async getStoreInfo(@Query('collectionName') collectionName?: string) {
    console.log('Controller received collectionName:', collectionName);
    return this.vectorizationService.getStoreInfo(collectionName);
  }
}