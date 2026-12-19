import React from 'react';

export function CardSkeleton({ height = 140 }) {
  return <div className="skeleton" style={{ width: '100%', height, borderRadius: 16 }} />;
}

export function DashboardSkeleton() {
  return (
    <div>
      <div className="grid-stats">
        {[1, 2, 3, 4].map((i) => (
          <CardSkeleton key={i} height={106} />
        ))}
      </div>
      <div className="grid-2">
        <CardSkeleton height={280} />
        <CardSkeleton height={280} />
      </div>
    </div>
  );
}
