import {
  ApplicationDomainError,
  applyValueChanges,
  canonicalTemplateId,
  resolveTemplateIdentity,
  validateValueChanges,
} from '@ukimmigrationcompass/application-domain';

describe('application domain contract', () => {
  const fields = [
    {
      id: 'nationality',
      section: 'Identity',
      label: 'Nationality',
      dataType: 'country' as const,
      required: true,
      maxLength: 80,
    },
    {
      id: 'planned_date',
      section: 'Application',
      label: 'Planned date',
      dataType: 'date' as const,
      required: false,
    },
  ];

  it('resolves canonical template versions without silently upgrading aliases', () => {
    expect(canonicalTemplateId('student-application-template')).toBe(
      'student-visa-application-flow',
    );
    expect(
      resolveTemplateIdentity('student-application-template', 3),
    ).toMatchObject({ id: 'student-visa-application-flow', version: 3 });
    expect(
      resolveTemplateIdentity('student-application-template', 2),
    ).toBeUndefined();
  });

  it('validates and reduces only known submitted values', () => {
    const validated = validateValueChanges(fields, {
      nationality: 'France',
      planned_date: '2026-09-01',
    });
    expect(applyValueChanges({ nationality: 'China' }, validated)).toEqual({
      nationality: 'France',
      planned_date: '2026-09-01',
    });
    expect(() => validateValueChanges(fields, { unknown: 'value' })).toThrow(
      ApplicationDomainError,
    );
    expect(() =>
      validateValueChanges(fields, { planned_date: 'September' }),
    ).toThrow(ApplicationDomainError);
  });
});
