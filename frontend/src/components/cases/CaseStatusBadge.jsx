import React from 'react';
import { Badge } from '../common/Badge';
import { Clock, CheckCircle2, Archive } from 'lucide-react';

export function CaseStatusBadge({ status = 'ACTIVE' }) {
  const normStatus = (status || 'ACTIVE').toUpperCase();

  switch (normStatus) {
    case 'ACTIVE':
      return <Badge variant="cyan" icon={Clock}>Active</Badge>;
    case 'REVIEWED':
      return <Badge variant="emerald" icon={CheckCircle2}>Reviewed</Badge>;
    case 'ARCHIVED':
      return <Badge variant="neutral" icon={Archive}>Archived</Badge>;
    default:
      return <Badge variant="neutral">{normStatus}</Badge>;
  }
}
