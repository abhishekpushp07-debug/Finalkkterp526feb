import React from 'react';

/**
 * PageSkeleton - Universal skeleton loader for instant UI feedback
 * Shows immediately (0.2s) while actual data loads (2-3s)
 * 
 * Usage:
 * if (loading) return <PageSkeleton type="list" title="Bills" />;
 * if (loading) return <PageSkeleton type="dashboard" />;
 * if (loading) return <PageSkeleton type="form" />;
 * if (loading) return <PageSkeleton type="detail" />;
 */

const shimmerStyle = {
  background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)',
  backgroundSize: '200% 100%',
  animation: 'shimmer 1.5s infinite',
};

const shimmerTeal = {
  background: 'linear-gradient(90deg, rgba(13,148,136,0.1) 25%, rgba(13,148,136,0.2) 50%, rgba(13,148,136,0.1) 75%)',
  backgroundSize: '200% 100%',
  animation: 'shimmer 1.5s infinite',
};

// Skeleton for list/table pages (Bills, Payments, Challans, etc.)
const ListSkeleton = ({ title }) => (
  <div style={{ padding: '20px 16px' }}>
    {/* Header */}
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
      <div>
        <div style={{ width: 120, height: 24, borderRadius: 8, ...shimmerStyle, marginBottom: 6 }} />
        <div style={{ width: 80, height: 12, borderRadius: 4, ...shimmerStyle }} />
      </div>
      <div style={{ width: 100, height: 40, borderRadius: 10, ...shimmerTeal }} />
    </div>
    
    {/* Filter Bar */}
    <div style={{ display: 'flex', gap: 10, marginBottom: 20, flexWrap: 'wrap' }}>
      {[120, 140, 100, 80].map((w, i) => (
        <div key={i} style={{ width: w, height: 36, borderRadius: 8, ...shimmerStyle }} />
      ))}
    </div>
    
    {/* List Items */}
    {[1, 2, 3, 4, 5, 6].map(i => (
      <div key={i} style={{
        background: '#fff', borderRadius: 14, padding: 16, marginBottom: 12,
        border: '1px solid #f1f5f9', display: 'flex', alignItems: 'center', gap: 14,
      }}>
        <div style={{ width: 44, height: 44, borderRadius: 12, ...shimmerTeal, flexShrink: 0 }} />
        <div style={{ flex: 1 }}>
          <div style={{ width: '60%', height: 16, borderRadius: 6, ...shimmerStyle, marginBottom: 8 }} />
          <div style={{ width: '40%', height: 12, borderRadius: 4, ...shimmerStyle }} />
        </div>
        <div style={{ width: 80, height: 20, borderRadius: 6, ...shimmerStyle }} />
      </div>
    ))}
  </div>
);

// Skeleton for dashboard-style pages
const DashboardSkeleton = () => (
  <div style={{ padding: '20px 16px' }}>
    {/* Welcome Header */}
    <div style={{
      background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18,
      padding: '18px 20px', marginBottom: 20, boxShadow: '0 2px 4px rgba(0,0,0,0.03)',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <div style={{ width: 48, height: 48, borderRadius: 14, ...shimmerTeal }} />
        <div>
          <div style={{ width: 160, height: 18, borderRadius: 6, ...shimmerStyle, marginBottom: 6 }} />
          <div style={{ width: 100, height: 12, borderRadius: 4, ...shimmerStyle }} />
        </div>
      </div>
    </div>
    
    {/* KPI Cards Grid */}
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12, marginBottom: 20 }}>
      {[1, 2, 3, 4].map(i => (
        <div key={i} style={{
          background: `linear-gradient(145deg, ${i % 2 === 0 ? '#f0fdf4' : '#faf5ff'}, ${i % 2 === 0 ? '#dcfce7' : '#fae8ff'})`,
          borderRadius: 16, padding: 16, height: 100,
        }}>
          <div style={{ width: 36, height: 36, borderRadius: 10, ...shimmerTeal, marginBottom: 10 }} />
          <div style={{ width: '70%', height: 20, borderRadius: 6, ...shimmerStyle, marginBottom: 6 }} />
          <div style={{ width: '50%', height: 12, borderRadius: 4, ...shimmerStyle }} />
        </div>
      ))}
    </div>
    
    {/* Chart Area */}
    <div style={{
      background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18,
      padding: 20, height: 200,
    }}>
      <div style={{ width: 140, height: 16, borderRadius: 6, ...shimmerStyle, marginBottom: 16 }} />
      <div style={{ width: '100%', height: 150, borderRadius: 12, ...shimmerStyle }} />
    </div>
  </div>
);

// Skeleton for form pages
const FormSkeleton = () => (
  <div style={{ padding: '20px 16px', maxWidth: 600, margin: '0 auto' }}>
    {/* Header */}
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 24 }}>
      <div style={{ width: 40, height: 40, borderRadius: 10, ...shimmerStyle }} />
      <div style={{ width: 180, height: 24, borderRadius: 8, ...shimmerStyle }} />
    </div>
    
    {/* Form Card */}
    <div style={{
      background: '#fff', borderRadius: 18, padding: 24,
      border: '1px solid #f1f5f9', boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
    }}>
      {[1, 2, 3, 4, 5].map(i => (
        <div key={i} style={{ marginBottom: 20 }}>
          <div style={{ width: 100, height: 12, borderRadius: 4, ...shimmerStyle, marginBottom: 8 }} />
          <div style={{ width: '100%', height: 48, borderRadius: 12, ...shimmerStyle }} />
        </div>
      ))}
      
      {/* Submit Button */}
      <div style={{ width: '100%', height: 52, borderRadius: 14, ...shimmerTeal, marginTop: 8 }} />
    </div>
  </div>
);

// Skeleton for detail pages
const DetailSkeleton = () => (
  <div style={{ padding: '20px 16px' }}>
    {/* Header */}
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
      <div style={{ width: 40, height: 40, borderRadius: 10, ...shimmerStyle }} />
      <div>
        <div style={{ width: 200, height: 20, borderRadius: 6, ...shimmerStyle, marginBottom: 6 }} />
        <div style={{ width: 120, height: 14, borderRadius: 4, ...shimmerStyle }} />
      </div>
    </div>
    
    {/* Info Cards */}
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12, marginBottom: 20 }}>
      {[1, 2, 3, 4].map(i => (
        <div key={i} style={{
          background: '#fff', borderRadius: 14, padding: 16,
          border: '1px solid #f1f5f9',
        }}>
          <div style={{ width: '60%', height: 12, borderRadius: 4, ...shimmerStyle, marginBottom: 8 }} />
          <div style={{ width: '80%', height: 18, borderRadius: 6, ...shimmerStyle }} />
        </div>
      ))}
    </div>
    
    {/* Table */}
    <div style={{ background: '#fff', borderRadius: 16, padding: 16, border: '1px solid #f1f5f9' }}>
      <div style={{ width: 140, height: 16, borderRadius: 6, ...shimmerStyle, marginBottom: 16 }} />
      {[1, 2, 3].map(i => (
        <div key={i} style={{
          display: 'flex', gap: 12, padding: '12px 0',
          borderBottom: i < 3 ? '1px solid #f1f5f9' : 'none',
        }}>
          <div style={{ width: '30%', height: 14, borderRadius: 4, ...shimmerStyle }} />
          <div style={{ width: '40%', height: 14, borderRadius: 4, ...shimmerStyle }} />
          <div style={{ width: '20%', height: 14, borderRadius: 4, ...shimmerStyle }} />
        </div>
      ))}
    </div>
  </div>
);

// Skeleton for report pages
const ReportSkeleton = () => (
  <div style={{ padding: '20px 16px' }}>
    {/* Header */}
    <div style={{
      background: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', borderRadius: 18,
      padding: '20px', marginBottom: 20,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <div style={{ width: 44, height: 44, borderRadius: 12, ...shimmerTeal }} />
        <div>
          <div style={{ width: 180, height: 20, borderRadius: 6, ...shimmerStyle, marginBottom: 6 }} />
          <div style={{ width: 120, height: 12, borderRadius: 4, ...shimmerStyle }} />
        </div>
      </div>
    </div>
    
    {/* Filters */}
    <div style={{ display: 'flex', gap: 10, marginBottom: 20, flexWrap: 'wrap' }}>
      {[150, 150, 120, 80].map((w, i) => (
        <div key={i} style={{ width: w, height: 40, borderRadius: 10, ...shimmerStyle }} />
      ))}
    </div>
    
    {/* Summary Cards */}
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12, marginBottom: 20 }}>
      {[1, 2, 3, 4].map(i => (
        <div key={i} style={{ background: '#fff', borderRadius: 14, padding: 16, border: '1px solid #e2e8f0' }}>
          <div style={{ width: '70%', height: 12, borderRadius: 4, ...shimmerStyle, marginBottom: 10 }} />
          <div style={{ width: '50%', height: 22, borderRadius: 6, ...shimmerStyle }} />
        </div>
      ))}
    </div>
    
    {/* KPI Cards */}
    {[1, 2, 3, 4].map(i => (
      <div key={i} style={{
        background: 'linear-gradient(145deg, #f0fdf4, #dcfce7)', borderRadius: 14,
        padding: 14, marginBottom: 10, display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      }}>
        <div style={{ width: '60%', height: 14, borderRadius: 4, ...shimmerStyle }} />
        <div style={{ width: 80, height: 20, borderRadius: 6, ...shimmerStyle }} />
      </div>
    ))}
  </div>
);

// Main PageSkeleton component
const PageSkeleton = ({ type = 'list', title = '' }) => {
  const renderSkeleton = () => {
    switch (type) {
      case 'dashboard':
        return <DashboardSkeleton />;
      case 'form':
        return <FormSkeleton />;
      case 'detail':
        return <DetailSkeleton />;
      case 'report':
        return <ReportSkeleton />;
      case 'list':
      default:
        return <ListSkeleton title={title} />;
    }
  };

  return (
    <div 
      data-testid="page-skeleton"
      className="-m-4 sm:-m-6 min-h-screen"
      style={{ 
        background: 'linear-gradient(160deg, #f8fafc 0%, #f1f5f9 50%, #e2e8f0 100%)',
        WebkitOverflowScrolling: 'touch',
        touchAction: 'manipulation',
      }}
    >
      {renderSkeleton()}
      <style>{`
        @keyframes shimmer {
          0% { background-position: 200% 0; }
          100% { background-position: -200% 0; }
        }
      `}</style>
    </div>
  );
};

export default PageSkeleton;
export { ListSkeleton, DashboardSkeleton, FormSkeleton, DetailSkeleton, ReportSkeleton };
