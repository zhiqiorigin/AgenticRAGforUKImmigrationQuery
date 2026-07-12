import { Controller, Get, Param, Query } from '@nestjs/common';
import { PolicyPageListQueryDto } from './dto/policy-page-list-query.dto';
import { PolicyService } from './policy.service';

@Controller('policy')
export class PolicyController {
  constructor(private readonly policyService: PolicyService) {}

  @Get('pages')
  listPages(@Query() query: PolicyPageListQueryDto) {
    return this.policyService.listPages(query);
  }

  @Get('pages/:id')
  getPage(@Param('id') id: string) {
    return this.policyService.getPage(id);
  }

  @Get('pages/:id/relations')
  getPageRelations(@Param('id') id: string) {
    return this.policyService.getPageRelations(id);
  }

  @Get('graph')
  getGraph() {
    return this.policyService.getGraph();
  }

  @Get('by-url')
  getPageByUrl(@Query('url') url: string) {
    return this.policyService.getPageByUrl(url);
  }

  @Get('source-status')
  sourceStatus() {
    return this.policyService.sourceStatus();
  }
}
