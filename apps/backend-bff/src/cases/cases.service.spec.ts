import {
  BadRequestException,
  ConflictException,
  NotFoundException,
} from '@nestjs/common';
import { CasesService } from './cases.service';

describe('CasesService', () => {
  let service: CasesService;

  beforeEach(() => {
    service = new CasesService();
  });

  it('creates, lists, updates, and reads user-owned cases', async () => {
    const visaCase = await service.create('user-1', {
      route: 'Skilled Worker',
      nationality: 'China',
    });

    expect(visaCase.knownFacts).toEqual(
      expect.objectContaining({
        route: 'Skilled Worker',
        nationality: 'China',
      }),
    );
    expect((await service.list('user-1')).items).toHaveLength(1);
    expect((await service.list('user-2')).items).toHaveLength(0);

    const updated = await service.update('user-1', visaCase.id, {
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

  it('does not allow reading another user case', async () => {
    const visaCase = await service.create('user-1', {});

    await expect(service.getForUser('user-2', visaCase.id)).rejects.toThrow(
      NotFoundException,
    );
  });

  it('syncs agent facts and missing facts', async () => {
    const visaCase = await service.create('user-1', { route: 'Student' });

    const updated = await service.mergeAgentState('user-1', visaCase.id, {
      knownFacts: { stage: 'switching' },
      missingFacts: ['expiry date'],
    });

    expect(updated.knownFacts).toEqual(
      expect.objectContaining({ route: 'Student', stage: 'switching' }),
    );
    expect(updated.missingFacts).toEqual(['expiry date']);
  });

  it('replaces submitted application facts while retaining canonical case fields', async () => {
    const visaCase = await service.create('user-1', {
      route: 'Student',
      knownFacts: { sponsor: 'Old sponsor', nationality: 'India' },
    });

    const updated = await service.update('user-1', visaCase.id, {
      knownFacts: { nationality: 'Canada' },
    });

    expect(updated.knownFacts).toEqual({
      nationality: 'Canada',
      route: 'Student',
    });
  });

  it('projects and updates form values with a server-owned application revision', async () => {
    const visaCase = await service.create('user-1', {
      route: 'Student visa',
      workflow: {
        version: 1,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [
          {
            id: 'nationality',
            value: '',
            status: 'missing',
            source: 'template',
          },
          { id: 'has_cas', value: '', status: 'missing', source: 'template' },
        ],
      },
    });

    expect(await service.getFormData('user-1', visaCase.id)).toEqual({
      schemaVersion: 1,
      templateId: 'student-visa-application-flow',
      templateVersion: 3,
      applicationRevision: 1,
      applicationVersion: 1,
      values: { nationality: '', has_cas: '' },
    });

    const updated = await service.updateFormData('user-1', visaCase.id, 1, {
      nationality: 'China',
    });

    expect(updated.applicationRevision).toBe(2);
    expect(updated.applicationVersion).toBe(1);
    expect(updated.values).toEqual({
      nationality: 'China',
      has_cas: '',
    });
    expect(
      (
        (await service.getForUser('user-1', visaCase.id)).workflow
          ?.fields as Array<Record<string, unknown>>
      )[0],
    ).toEqual(
      expect.objectContaining({
        id: 'nationality',
        value: 'China',
        status: 'confirmed',
        source: 'user',
      }),
    );
  });

  it('derives field completion status from the formal form value', async () => {
    const visaCase = await service.create('user-1', {
      workflow: {
        version: 1,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [
          { id: 'nationality', value: 'China', status: 'missing' },
          { id: 'has_cas', value: '', status: 'confirmed' },
        ],
      },
    });

    expect(visaCase.workflow?.fields).toEqual([
      expect.objectContaining({
        id: 'nationality',
        value: 'China',
        status: 'confirmed',
      }),
      expect.objectContaining({
        id: 'has_cas',
        value: '',
        status: 'missing',
      }),
    ]);
  });

  it('rejects stale and unknown-field form updates', async () => {
    const visaCase = await service.create('user-1', {
      workflow: {
        version: 1,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [{ id: 'nationality', value: '' }],
      },
    });

    await expect(
      service.updateFormData('user-1', visaCase.id, 2, {
        nationality: 'China',
      }),
    ).rejects.toThrow(ConflictException);
    await expect(
      service.updateFormData('user-1', visaCase.id, 1, {
        unknown_field: 'value',
      }),
    ).rejects.toThrow(BadRequestException);
  });

  it('advances field revisions across an ABA edit without creating application versions', async () => {
    const visaCase = await service.create('user-1', {
      workflow: {
        version: 1,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [
          {
            id: 'nationality',
            label: 'Nationality',
            type: 'country',
            value: 'China',
          },
        ],
      },
    });

    await service.updateFormData('user-1', visaCase.id, 1, {
      nationality: 'France',
    });
    await service.updateFormData('user-1', visaCase.id, 2, {
      nationality: 'China',
    });

    const bundle = await service.buildAgentRuntimeBundle('user-1');
    const snapshot = Object.values(bundle.trustedSnapshots)[0];
    expect(snapshot.applicationRevision).toBe(3);
    expect(snapshot.applicationVersion).toBe(1);
    expect(snapshot.fieldRevisions.nationality).toBe(3);
    expect(snapshot.values.nationality).toBe('China');
  });

  it('saves workflow progress as a revision without creating a version checkpoint', async () => {
    const visaCase = await service.create('user-1', {
      workflow: {
        version: 48,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [{ id: 'nationality', label: 'Nationality', value: 'China' }],
        flowProgress: {
          schemaVersion: 1,
          steps: [{ id: 'details', title: 'Details', status: 'not_started' }],
        },
      },
    });

    expect(visaCase.applicationVersion).toBe(1);
    expect(visaCase.workflow?.version).toBe(1);

    const updated = await service.update('user-1', visaCase.id, {
      workflow: {
        ...visaCase.workflow,
        version: 99,
        flowProgress: {
          schemaVersion: 1,
          steps: [{ id: 'details', title: 'Details', status: 'completed' }],
        },
      },
    });

    expect(updated.applicationRevision).toBe(2);
    expect(updated.applicationVersion).toBe(1);
    expect(updated.workflowVersion).toBe(1);
    expect(updated.workflow?.version).toBe(1);

    const bundle = await service.buildAgentRuntimeBundle('user-1');
    const snapshot = Object.values(bundle.trustedSnapshots)[0];
    expect(snapshot.fieldRevisions.nationality).toBe(1);
  });

  it('exposes schema-rendered flow progress to the application agent', async () => {
    await service.create('user-1', {
      workflow: {
        version: 1,
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        fields: [{ id: 'nationality', value: 'China' }],
        steps: [{ id: 'legacy-step', status: 'not_started' }],
        flowProgress: {
          schemaVersion: 1,
          updatedAt: new Date().toISOString(),
          steps: [
            { id: 'context', title: 'Context', status: 'completed' },
            { id: 'result', title: 'Result', status: 'completed' },
          ],
        },
      },
    });

    const bundle = await service.buildAgentRuntimeBundle('user-1');
    const snapshots = bundle.publicBundle.snapshotsByCaseRef as Record<
      string,
      { progress: Array<Record<string, unknown>> }
    >;
    expect(Object.values(snapshots)[0].progress).toEqual([
      { id: 'context', title: 'Context', status: 'completed' },
      { id: 'result', title: 'Result', status: 'completed' },
    ]);
  });
});
