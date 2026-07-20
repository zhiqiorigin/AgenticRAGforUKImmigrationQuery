import { Injectable, NotFoundException } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { CreateCaseDto } from './dto/create-case.dto';
import { CaseListQueryDto } from './dto/case-list-query.dto';
import { UpdateCaseDto } from './dto/update-case.dto';
import { VisaCase } from './entities/visa-case.entity';

@Injectable()
export class CasesService {
  private readonly cases = new Map<string, VisaCase>();

  create(userId: string, input: CreateCaseDto = {}): VisaCase {
    const now = new Date().toISOString();
    const visaCase: VisaCase = {
      id: randomUUID(),
      userId,
      title: input.title?.trim() || this.defaultTitle(input),
      status: 'active',
      route: input.route,
      nationality: input.nationality,
      location: input.location,
      stage: input.stage,
      dependants: input.dependants,
      knownFacts: this.buildKnownFacts(input),
      missingFacts: [],
      createdAt: now,
      updatedAt: now,
      archivedAt: null,
    };

    this.cases.set(visaCase.id, visaCase);
    return { ...visaCase };
  }

  list(userId: string, query: CaseListQueryDto = {}) {
    const status = query.status ?? 'active';
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const items = [...this.cases.values()]
      .filter((item) => item.userId === userId && item.status === status)
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));

    return {
      items: items.slice(offset, offset + limit).map((item) => ({ ...item })),
      total: items.length,
      limit,
      offset,
    };
  }

  getForUser(userId: string, caseId: string): VisaCase {
    const visaCase = this.cases.get(caseId);
    if (!visaCase || visaCase.userId !== userId) {
      throw new NotFoundException({
        code: 'case_not_found',
        message: 'Case not found',
      });
    }
    return { ...visaCase };
  }

  update(userId: string, caseId: string, input: UpdateCaseDto): VisaCase {
    const existing = this.getForUser(userId, caseId);
    const now = new Date().toISOString();
    const updated: VisaCase = {
      ...existing,
      title: input.title?.trim() || existing.title,
      status: input.status ?? existing.status,
      route: input.route ?? existing.route,
      nationality: input.nationality ?? existing.nationality,
      location: input.location ?? existing.location,
      stage: input.stage ?? existing.stage,
      dependants: input.dependants ?? existing.dependants,
      knownFacts: this.buildKnownFacts({
        route: input.route ?? existing.route,
        nationality: input.nationality ?? existing.nationality,
        location: input.location ?? existing.location,
        stage: input.stage ?? existing.stage,
        dependants: input.dependants ?? existing.dependants,
        knownFacts: input.knownFacts ?? existing.knownFacts,
      }),
      updatedAt: now,
      archivedAt:
        input.status === 'archived'
          ? now
          : input.status === 'active'
            ? null
            : existing.archivedAt,
    };

    this.cases.set(caseId, updated);
    return { ...updated };
  }

  mergeAgentState(
    userId: string,
    caseId: string,
    input: {
      knownFacts?: Record<string, unknown>;
      missingFacts?: string[];
    },
  ): VisaCase {
    const existing = this.getForUser(userId, caseId);
    const updated: VisaCase = {
      ...existing,
      knownFacts: {
        ...existing.knownFacts,
        ...(input.knownFacts ?? {}),
      },
      missingFacts: input.missingFacts ?? existing.missingFacts,
      updatedAt: new Date().toISOString(),
    };

    this.cases.set(caseId, updated);
    return { ...updated };
  }

  private defaultTitle(input: CreateCaseDto): string {
    return input.route ? `${input.route} case` : 'Visa case';
  }

  private buildKnownFacts(input: CreateCaseDto): Record<string, unknown> {
    return {
      ...(input.knownFacts ?? {}),
      ...(input.route ? { route: input.route } : {}),
      ...(input.nationality ? { nationality: input.nationality } : {}),
      ...(input.location ? { location: input.location } : {}),
      ...(input.stage ? { stage: input.stage } : {}),
      ...(input.dependants !== undefined ? { dependants: input.dependants } : {}),
    };
  }
}
