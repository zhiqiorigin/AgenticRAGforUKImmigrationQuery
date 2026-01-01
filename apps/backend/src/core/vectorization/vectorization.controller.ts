import { Controller, Get } from '@nestjs/common';
import { VectorizationService } from './vectorization.service';

@Controller('vectorization')
export class VectorizationController {
  constructor(private readonly vectorizationService: VectorizationService) {}

  @Get('storeInfo')
  async getStoreInfo() {
    return this.vectorizationService.getStoreInfo();
  }
}