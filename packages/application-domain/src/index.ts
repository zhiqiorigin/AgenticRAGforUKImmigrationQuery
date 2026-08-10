export type ApplicationValue = string | null;
export type ApplicationValues = Record<string, ApplicationValue>;

export type ApplicationFieldDataType =
  | 'text'
  | 'date'
  | 'country'
  | 'boolean'
  | 'textarea';

export interface ApplicationFieldDescriptor {
  id: string;
  section: string;
  label: string;
  dataType: ApplicationFieldDataType;
  required: boolean;
  visible?: boolean;
  options?: string[];
  minLength?: number;
  maxLength?: number;
}

export interface ApplicationTemplateIdentity {
  id: string;
  version: number;
  route: string;
}

export const APPLICATION_TEMPLATE_IDENTITIES = {
  student: {
    id: 'student-visa-application-flow',
    version: 3,
    route: 'Student visa',
  },
  'skilled-worker': {
    id: 'skilled-worker-visa-application-flow',
    version: 2,
    route: 'Skilled Worker visa',
  },
  family: {
    id: 'family-visa-application-flow',
    version: 2,
    route: 'Family visa',
  },
  visitor: {
    id: 'standard-visitor-tourism-application-flow',
    version: 3,
    route: 'Standard Visitor visa',
  },
  unknown: {
    id: 'unknown-application-flow',
    version: 1,
    route: 'Route not confirmed',
  },
} as const satisfies Record<string, ApplicationTemplateIdentity>;

export type ApplicationRouteKey = keyof typeof APPLICATION_TEMPLATE_IDENTITIES;

export const LEGACY_APPLICATION_TEMPLATE_ALIASES: Readonly<
  Record<string, string>
> = {
  'student-application-template': 'student-visa-application-flow',
  'skilled-worker-application-template':
    'skilled-worker-visa-application-flow',
  'family-application-template': 'family-visa-application-flow',
  'visitor-application-template':
    'standard-visitor-tourism-application-flow',
};

export function canonicalTemplateId(templateId: string): string {
  return LEGACY_APPLICATION_TEMPLATE_ALIASES[templateId] ?? templateId;
}

export function defaultFieldOptions(
  fieldId: string,
  dataType: ApplicationFieldDataType,
): string[] | undefined {
  if (dataType === 'boolean') return ['Yes', 'No'];
  if (fieldId === 'application_location') {
    return ['Inside the UK', 'Outside the UK'];
  }
  return undefined;
}

export function resolveTemplateIdentity(
  templateId: string,
  templateVersion: number,
): ApplicationTemplateIdentity | undefined {
  const canonicalId = canonicalTemplateId(templateId);
  return Object.values(APPLICATION_TEMPLATE_IDENTITIES).find(
    (identity) =>
      identity.id === canonicalId && identity.version === templateVersion,
  );
}

export function normalizeApplicationValue(value: unknown): ApplicationValue {
  if (value === null || value === undefined) return null;
  if (typeof value !== 'string') {
    throw new ApplicationDomainError(
      'invalid_form_value',
      'Application values must be strings or null.',
    );
  }
  return value;
}

export function validateApplicationValue(
  descriptor: ApplicationFieldDescriptor,
  value: unknown,
): ApplicationValue {
  const normalized = normalizeApplicationValue(value);
  if (normalized === null || normalized === '') return normalized;
  if (
    descriptor.minLength !== undefined &&
    normalized.length < descriptor.minLength
  ) {
    throw new ApplicationDomainError(
      'invalid_form_value',
      `${descriptor.label} is shorter than the supported minimum.`,
      descriptor.id,
    );
  }
  if (
    descriptor.maxLength !== undefined &&
    normalized.length > descriptor.maxLength
  ) {
    throw new ApplicationDomainError(
      'invalid_form_value',
      `${descriptor.label} is longer than the supported maximum.`,
      descriptor.id,
    );
  }
  if (
    descriptor.options?.length &&
    !descriptor.options.includes(normalized)
  ) {
    throw new ApplicationDomainError(
      'invalid_form_value',
      `${descriptor.label} must use one of the supported options.`,
      descriptor.id,
    );
  }
  if (
    descriptor.dataType === 'date' &&
    !/^\d{4}-\d{2}-\d{2}$/.test(normalized)
  ) {
    throw new ApplicationDomainError(
      'invalid_form_value',
      `${descriptor.label} must use YYYY-MM-DD format.`,
      descriptor.id,
    );
  }
  return normalized;
}

export function validateValueChanges(
  descriptors: readonly ApplicationFieldDescriptor[],
  changes: ApplicationValues,
): ApplicationValues {
  const byId = new Map(descriptors.map((descriptor) => [descriptor.id, descriptor]));
  const result: ApplicationValues = {};
  for (const [fieldId, value] of Object.entries(changes)) {
    const descriptor = byId.get(fieldId);
    if (!descriptor) {
      throw new ApplicationDomainError(
        'unknown_form_field',
        `Unknown application form field: ${fieldId}`,
        fieldId,
      );
    }
    if (descriptor.visible === false) {
      throw new ApplicationDomainError(
        'hidden_form_field',
        `Application field is not currently editable: ${fieldId}`,
        fieldId,
      );
    }
    result[fieldId] = validateApplicationValue(descriptor, value);
  }
  return result;
}

export function applyValueChanges(
  current: ApplicationValues,
  changes: ApplicationValues,
): ApplicationValues {
  return { ...current, ...changes };
}

export class ApplicationDomainError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly fieldId?: string,
  ) {
    super(message);
    this.name = 'ApplicationDomainError';
  }
}
