import type { FormFieldData } from '../portal.types'

export const INITIAL_FORM_FIELDS: FormFieldData[] = [
  // Personal info
  { id: 'fullName', label: 'Full Name (as on passport)', value: '', status: 'pending', section: 'personal' },
  { id: 'dob', label: 'Date of Birth', value: '', status: 'pending', section: 'personal' },
  { id: 'nationality', label: 'Nationality', value: 'Chinese', status: 'filled', section: 'personal' },
  { id: 'passportNumber', label: 'Passport Number', value: '', status: 'pending', section: 'personal' },
  { id: 'passportExpiry', label: 'Passport Expiry Date', value: '', status: 'pending', section: 'personal' },

  // Visa details
  { id: 'visaType', label: 'Visa Category', value: 'Student (Tier 4)', status: 'filled', section: 'visa' },
  { id: 'casNumber', label: 'CAS Reference Number', value: 'E20-XXXX-XXXX', status: 'filled', section: 'visa' },
  { id: 'courseTitle', label: 'Course Title', value: '', status: 'pending', section: 'visa' },
  { id: 'institution', label: 'Institution', value: '', status: 'pending', section: 'visa' },
  { id: 'courseStartDate', label: 'Course Start Date', value: '', status: 'pending', section: 'visa' },
  { id: 'courseEndDate', label: 'Course End Date', value: '', status: 'pending', section: 'visa' },
  { id: 'intendedArrival', label: 'Intended UK Arrival Date', value: '', status: 'pending', section: 'visa' },

  // Financial
  { id: 'maintenanceFunds', label: 'Maintenance Funds (£)', value: '', status: 'pending', section: 'visa' },
  { id: 'tuitionPaid', label: 'Tuition Fees Paid (£)', value: '', status: 'pending', section: 'visa' },
  { id: 'sponsorName', label: 'Financial Sponsor (if any)', value: '', status: 'needs-review', section: 'visa' },

  // Documents
  { id: 'hasEnglishTest', label: 'English Language Test', value: '', status: 'needs-review', section: 'documents' },
  { id: 'hasTbTest', label: 'TB Test Certificate', value: 'Not required', status: 'filled', section: 'documents' },
  { id: 'hasAtas', label: 'ATAS Certificate (if applicable)', value: '', status: 'needs-review', section: 'documents' },
]
