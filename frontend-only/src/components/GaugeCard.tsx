type GaugeCardProps = {
  title: string;
  value: number;
  unit: string;
  min: number;
  max: number;
  optimalMax: number;
  icon: React.ReactNode;
  colorClass: string;
};
import { useTranslation } from 'react-i18next';

export default function GaugeCard({
  title,
  value,
  unit,
  min,
  max,
  optimalMax,
  icon,
  colorClass,
}: GaugeCardProps) {
  const { t } = useTranslation();
  const percentage = Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));
  const isOver = value > optimalMax;
  const status = isOver ? t('common.elevated') : t('common.normal');
  const statusColor = isOver ? 'text-amber-600 bg-amber-50' : 'text-green-600 bg-green-50';

  return (
    <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-sm hover:shadow-md transition-shadow duration-300 animate-slide-up">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className={`w-11 h-11 rounded-xl flex items-center justify-center ${colorClass}`}>
            {icon}
          </div>
          <div>
            <h3 className="text-sm font-semibold text-stone-700">{title}</h3>
            <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${statusColor}`}>
              {status}
            </span>
          </div>
        </div>
      </div>

      <div className="flex items-baseline gap-1.5 mb-3">
        <span className="text-4xl font-bold text-stone-800 tabular-nums">{value.toFixed(1)}</span>
        <span className="text-sm font-medium text-stone-500">{unit}</span>
      </div>

      <div className="w-full h-2 bg-stone-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${
            isOver ? 'bg-gradient-to-r from-amber-400 to-red-500' : 'bg-gradient-to-r from-green-500 to-lime-400'
          }`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <div className="flex justify-between mt-1.5">
        <span className="text-[10px] text-stone-400">{min}</span>
        <span className="text-[10px] text-stone-400">{max}</span>
      </div>
    </div>
  );
}
