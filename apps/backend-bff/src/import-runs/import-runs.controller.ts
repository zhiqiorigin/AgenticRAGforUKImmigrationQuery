import { Controller, Get, Query } from '@nestjs/common';
import { ImportRunListQueryDto } from './dto/import-run-list-query.dto';
import { ImportRunsService } from './import-runs.service';

@Controller('import-runs')
export class ImportRunsController {
  constructor(private readonly importRunsService: ImportRunsService) {}

  @Get()
  list(@Query() query: ImportRunListQueryDto) {
    return this.importRunsService.list(query);
  }
}
