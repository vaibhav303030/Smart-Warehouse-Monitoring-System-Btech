import { useTranslation } from 'react-i18next';
import type { DeviceStatus } from '../hooks/useDeviceStatus';

interface DeviceStatusIndicatorProps {
  status: DeviceStatus;
  hasError?: boolean;
  compact?: boolean;
}

const statusStyles: Record<DeviceStatus, { dot: string; text: string; label: string }> = {
  online: { dot: 'bg-green-500', text: 'text-green-700', label: 'common.online' },
  offline: { dot: 'bg-red-500', text: 'text-red-700', label: 'common.offline' },
  checking: { dot: 'bg-yellow-500', text: 'text-yellow-700', label: 'common.checking' },
  unknown: { dot: 'bg-stone-400', text: 'text-stone-600', label: 'common.unknown' },
};

export default function DeviceStatusIndicator({
  status,
  hasError = false,
  compact = false,
}: DeviceStatusIndicatorProps) {
  const { t } = useTranslation();
  const style = statusStyles[status];

  return (
    <div className={compact ? 'flex items-center gap-2' : 'flex flex-col items-start gap-1'}>
      <span className="inline-flex items-center gap-2" aria-live="polite">
        <span className={`h-2 w-2 rounded-full ${style.dot}`} />
        <span className={`text-sm font-semibold ${style.text}`}>{t(style.label)}</span>
      </span>
      {!compact && hasError && (
        <span className="text-xs text-stone-500">{t('errors.deviceStatus')}</span>
      )}
    </div>
  );
}
