import {
  Body,
  Controller,
  Get,
  NotFoundException,
  Param,
  ParseIntPipe,
  Post,
  Query,
  Res,
  UseGuards,
} from '@nestjs/common';
import type { Response } from 'express';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ProductTelemetryBatchDto } from './dto/product-telemetry.dto';
import { ObservabilityService } from './observability.service';
import { OperationsAccessGuard } from './operations-access.guard';
import { TrafficMonitoringService } from './traffic-monitoring.service';

@Controller('bff')
export class MonitoringController {
  constructor(
    private readonly monitoring: TrafficMonitoringService,
    private readonly observability: ObservabilityService,
  ) {}

  @Get('monitoring')
  monitoringSnapshot() {
    return this.monitoring.snapshot();
  }

  @Get('metrics')
  legacyMetricsSnapshot() {
    return this.monitoring.snapshot();
  }

  @Get('metrics/prometheus')
  prometheus(@Res() response: Response) {
    response
      .type('text/plain; version=0.0.4')
      .send(this.monitoring.prometheus());
  }

  @Post('telemetry/events')
  ingestTelemetry(
    @Body() body: ProductTelemetryBatchDto,
    @CurrentUserContext() user: CurrentUser,
  ) {
    return this.observability.ingest(body, user);
  }

  @Get('operations/overview')
  @UseGuards(OperationsAccessGuard)
  overview(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.overview(rangeHours);
  }

  @Get('operations/agent-runs')
  @UseGuards(OperationsAccessGuard)
  runs(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
    @Query('limit', new ParseIntPipe({ optional: true })) limit = 50,
    @Query('cursor') cursor?: string,
  ) {
    return this.observability.listRuns(rangeHours, limit, cursor);
  }

  @Get('operations/agent-runs/:runId')
  @UseGuards(OperationsAccessGuard)
  async runDetail(@Param('runId') runId: string) {
    const detail = await this.observability.runDetail(runId);
    if (!detail)
      throw new NotFoundException({
        code: 'run_not_found',
        message: 'Agent run was not found.',
      });
    return detail;
  }

  @Get('operations/product-funnel')
  @UseGuards(OperationsAccessGuard)
  productFunnel(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.productFunnel(rangeHours);
  }

  @Get('operations/token-usage')
  @UseGuards(OperationsAccessGuard)
  tokenUsage(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.tokenUsage(rangeHours);
  }

  @Get('operations/errors')
  @UseGuards(OperationsAccessGuard)
  errors(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.errors(rangeHours);
  }

  @Get('operations/timeseries')
  @UseGuards(OperationsAccessGuard)
  timeseries(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.timeseries(rangeHours);
  }

  @Get('operations/frontend-telemetry')
  @UseGuards(OperationsAccessGuard)
  frontendTelemetry(
    @Query('rangeHours', new ParseIntPipe({ optional: true })) rangeHours = 24,
  ) {
    return this.observability.frontendTelemetry(rangeHours);
  }
}
