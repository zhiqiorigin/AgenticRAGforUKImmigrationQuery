import { NotFoundException } from '@nestjs/common';
import { CasesService } from './cases.service';

describe('CasesService', () => {
  let service: CasesService;

  beforeEach(() => {
    service = new CasesService();
  });

  it('creates, lists, updates, and reads user-owned cases', () => {
    const visaCase = service.create('user-1', {
      route: 'Skilled Worker',
      nationality: 'China',
    });

    expect(visaCase.knownFacts).toEqual(
      expect.objectContaining({
        route: 'Skilled Worker',
        nationality: 'China',
      }),
    );
    expect(service.list('user-1').items).toHaveLength(1);
    expect(service.list('user-2').items).toHaveLength(0);

    const updated = service.update('user-1', visaCase.id, {
      stage: 'submitted',
      knownFacts: { sponsor: 'licensed' },
    });

    expect(updated.knownFacts).toEqual(
      expect.objectContaining({
        route: 'Skilled Worker',
        stage: 'submitted',
        sponsor: 'licensed',
      }),
    );
  });

  it('does not allow reading another user case', () => {
    const visaCase = service.create('user-1', {});

    expect(() => service.getForUser('user-2', visaCase.id)).toThrow(NotFoundException);
  });

  it('syncs agent facts and missing facts', () => {
    const visaCase = service.create('user-1', { route: 'Student' });

    const updated = service.mergeAgentState('user-1', visaCase.id, {
      knownFacts: { stage: 'switching' },
      missingFacts: ['expiry date'],
    });

    expect(updated.knownFacts).toEqual(
      expect.objectContaining({ route: 'Student', stage: 'switching' }),
    );
    expect(updated.missingFacts).toEqual(['expiry date']);
  });

  it('replaces submitted application facts while retaining canonical case fields', () => {
    const visaCase = service.create('user-1', {
      route: 'Student',
      knownFacts: { sponsor: 'Old sponsor', nationality: 'India' },
    });

    const updated = service.update('user-1', visaCase.id, {
      knownFacts: { nationality: 'Canada' },
    });

    expect(updated.knownFacts).toEqual({
      nationality: 'Canada',
      route: 'Student',
    });
  });
});
