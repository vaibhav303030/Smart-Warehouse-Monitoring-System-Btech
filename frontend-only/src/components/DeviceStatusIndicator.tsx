import { useTranslation } from 'react-i18next';
import type { DeviceStatus } from '../lib/useDeviceStatus';

interface DeviceStatusIndicatorProps {
  status: DeviceStatus;
  hasError: boolean;
  compact?: boolean;
}

const statusStyles: Record<DeviceStatus, { badge: string; dot: string }> = {
  checking: { badge: 'bg-yellow-50 text-yellow-700', dot: 'bg-yellow-400' },
  online: { badge: 'bg-green-50 text-green-700', dot: 'bg-green-500' },
  offline: { badge: 'bg-red-50 text-red-700', dot: 'bg-red-500' },
  unknown: { badge: 'bg-stone-100 text-stone-600', dot: 'bg-stone-400' },
};

export default function DeviceStatusIndicator({
  status,
  hasError,
  compact = false,
}: DeviceStatusIndicatorProps) {
  const { t } = useTranslation();
  const styles = statusStyles[status];

  return (
    <div
      className={`flex flex-col gap-1 ${compact ? 'items-end' : 'items-start'}`}
      aria-live="polite"
    >
      <span className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-medium ${styles.badge}`}>
        <span className={`h-2 w-2 rounded-full ${styles.dot} ${status === 'checking' ? 'animate-pulse' : ''}`} />
        {t(`common.${status}`)}
      </span>
      {hasError && (
        <span className="max-w-56 text-right text-xs text-stone-500">
          {t('errors.deviceStatus')}
        </span>
      )}
    </div>
  );
}
