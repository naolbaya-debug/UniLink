import React, { useCallback, useEffect, useState } from 'react';
import { haptic } from '../lib/telegram.js';

function shortId(id) {
  return `${id.slice(0, 8)}…${id.slice(-6)}`;
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? 'Date unavailable'
    : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

export function AdminScreen({ api, onBack, onUnauthorized, onToast }) {
  const [status, setStatus] = useState('open');
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionId, setActionId] = useState(null);
  const [error, setError] = useState('');
  const [accessDenied, setAccessDenied] = useState(false);
  const [banTarget, setBanTarget] = useState(null);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError('');
    setAccessDenied(false);
    try {
      const rows = await api.getReports(status);
      setReports(rows);
    } catch (err) {
      if (err?.status === 403) setAccessDenied(true);
      else if (err?.status === 401) onUnauthorized?.(err);
      else setError(err?.message || 'Could not load reports. Try again.');
    } finally {
      setLoading(false);
    }
  }, [api, onUnauthorized, status]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const resolveReport = async (report) => {
    setActionId(report.id);
    setError('');
    try {
      await api.resolveReport(report.id);
      onToast?.('Report marked as resolved');
      await loadReports();
    } catch (err) {
      if (err?.status === 403) setAccessDenied(true);
      else if (err?.status === 401) onUnauthorized?.(err);
      else setError(err?.message || 'Could not resolve this report.');
    } finally {
      setActionId(null);
    }
  };

  const banReportedUser = async () => {
    if (!banTarget) return;
    setActionId(banTarget.id);
    setError('');
    try {
      await api.banUser(banTarget.reported_id);
      onToast?.('Account banned and active matches ended');
      setBanTarget(null);
      await loadReports();
    } catch (err) {
      if (err?.status === 403) setAccessDenied(true);
      else if (err?.status === 401) onUnauthorized?.(err);
      else setError(err?.message || 'Could not ban this account.');
    } finally {
      setActionId(null);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[390px] flex-col bg-surface px-margin pb-safe pt-safe">
      <header className="flex items-center gap-3 border-b border-outline-variant/40 py-4">
        <button
          type="button"
          aria-label="Back to profile"
          onClick={onBack}
          className="flex h-10 w-10 items-center justify-center rounded-full text-on-surface hover:bg-surface-container"
        >
          <span className="material-symbols-outlined">arrow_back</span>
        </button>
        <div className="min-w-0 flex-1">
          <p className="font-label-sm text-label-sm uppercase tracking-widest text-primary">
            Moderation
          </p>
          <h1 className="font-headline-md text-headline-md text-on-surface">Admin tools</h1>
        </div>
        <span className="material-symbols-outlined text-primary" aria-hidden="true">
          admin_panel_settings
        </span>
      </header>

      <main className="flex-1 space-y-4 py-5">
        <section className="rounded-lg bg-surface-container-lowest p-4 shadow-[0_8px_24px_rgba(139,124,246,0.08)]">
          <h2 className="font-subhead-lg text-subhead-lg text-on-surface">Safety reports</h2>
          <p className="mt-1 font-body-md text-body-md text-on-surface-variant">
            Review reports and take action on accounts.
          </p>
          <div className="mt-4 grid grid-cols-2 gap-2 rounded-full bg-surface-container-low p-1">
            {['open', 'resolved'].map((nextStatus) => (
              <button
                key={nextStatus}
                type="button"
                aria-pressed={status === nextStatus}
                onClick={() => {
                  haptic('light');
                  setStatus(nextStatus);
                }}
                className={`h-10 rounded-full font-label-md text-label-md capitalize transition-colors ${
                  status === nextStatus
                    ? 'bg-primary text-on-primary shadow-sm'
                    : 'text-on-surface-variant hover:bg-surface-container'
                }`}
              >
                {nextStatus}
              </button>
            ))}
          </div>
        </section>

        {error && (
          <div role="alert" className="rounded-DEFAULT border border-error/20 bg-error-container/50 p-3 text-on-error-container">
            <p className="font-body-md text-body-md">{error}</p>
            <button
              type="button"
              onClick={loadReports}
              className="mt-2 font-label-md text-label-md underline underline-offset-2"
            >
              Try again
            </button>
          </div>
        )}

        {accessDenied && (
          <section role="alert" className="rounded-lg bg-surface-container-lowest p-5 text-center">
            <span className="material-symbols-outlined text-3xl text-outline">lock</span>
            <h2 className="mt-2 font-headline-sm text-headline-sm text-on-surface">
              Admin access required
            </h2>
            <p className="mt-1 font-body-md text-body-md text-on-surface-variant">
              This account cannot access moderation tools.
            </p>
            <button
              type="button"
              onClick={onBack}
              className="mt-4 h-11 rounded-full bg-primary px-5 font-subhead-lg text-subhead-lg text-on-primary"
            >
              Back to profile
            </button>
          </section>
        )}

        {!accessDenied && loading && (
          <div className="flex items-center justify-center gap-2 py-10 text-on-surface-variant" role="status">
            <span className="h-5 w-5 animate-spin rounded-full border-2 border-primary/25 border-t-primary" />
            <span className="font-body-md text-body-md">Loading reports…</span>
          </div>
        )}

        {!accessDenied && !loading && !error && reports.length === 0 && (
          <section className="rounded-lg bg-surface-container-lowest px-5 py-8 text-center">
            <span className="material-symbols-outlined text-3xl text-tertiary">verified_user</span>
            <h2 className="mt-2 font-headline-sm text-headline-sm text-on-surface">
              No {status} reports
            </h2>
            <p className="mt-1 font-body-md text-body-md text-on-surface-variant">
              You&apos;re up to date.
            </p>
          </section>
        )}

        {!accessDenied && reports.map((report) => (
          <article
            key={report.id}
            className="space-y-3 rounded-lg bg-surface-container-lowest p-4 shadow-[0_8px_24px_rgba(139,124,246,0.08)]"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant">
                  Reported {formatDate(report.created_at)}
                </p>
                <span className={`mt-1 inline-flex rounded-full px-2.5 py-1 font-label-sm text-label-sm capitalize ${
                  report.status === 'open'
                    ? 'bg-secondary-fixed text-on-secondary-fixed-variant'
                    : 'bg-tertiary-fixed text-on-tertiary-fixed-variant'
                }`}>
                  {report.status}
                </span>
              </div>
              <span className="material-symbols-outlined text-outline" aria-hidden="true">
                flag
              </span>
            </div>

            <div className="rounded-DEFAULT bg-surface-container-low p-3">
              <p className="whitespace-pre-wrap break-words font-body-md text-body-md text-on-surface">
                {report.reason}
              </p>
            </div>

            <dl className="space-y-1 font-label-sm text-label-sm text-on-surface-variant">
              <div className="flex items-center justify-between gap-2">
                <dt>Reported user</dt>
                <dd title={report.reported_id} className="font-mono">{shortId(report.reported_id)}</dd>
              </div>
              <div className="flex items-center justify-between gap-2">
                <dt>Reporter</dt>
                <dd title={report.reporter_id} className="font-mono">{shortId(report.reporter_id)}</dd>
              </div>
            </dl>

            <div className="grid grid-cols-2 gap-2 pt-1">
              {report.status === 'open' && (
                <button
                  type="button"
                  disabled={actionId === report.id}
                  onClick={() => resolveReport(report)}
                  className="min-h-11 rounded-full bg-surface-container-high px-3 font-label-md text-label-md text-primary transition-colors hover:bg-primary-fixed disabled:opacity-50"
                >
                  {actionId === report.id ? 'Saving…' : 'Resolve'}
                </button>
              )}
              <button
                type="button"
                disabled={actionId === report.id}
                onClick={() => setBanTarget(report)}
                className={`min-h-11 rounded-full border border-error/25 px-3 font-label-md text-label-md text-error transition-colors hover:bg-error-container/40 disabled:opacity-50 ${report.status !== 'open' ? 'col-span-2' : ''}`}
              >
                Ban reported user
              </button>
            </div>
          </article>
        ))}
      </main>

      {banTarget && (
        <div className="fixed inset-0 z-[70] flex items-end justify-center bg-black/40 p-3 sm:items-center">
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="ban-confirm-title"
            className="w-full max-w-[370px] rounded-xl bg-surface-container-lowest p-5 shadow-2xl"
          >
            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-error-container text-on-error-container">
              <span className="material-symbols-outlined">person_off</span>
            </div>
            <h2 id="ban-confirm-title" className="font-headline-sm text-headline-sm text-on-surface">
              Ban this account?
            </h2>
            <p className="mt-2 font-body-md text-body-md text-on-surface-variant">
              This disables their access and ends their active matches. This action cannot be undone here.
            </p>
            <p className="mt-3 break-all rounded-DEFAULT bg-surface-container-low p-2 font-mono text-xs text-on-surface-variant">
              {banTarget.reported_id}
            </p>
            <div className="mt-5 grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setBanTarget(null)}
                className="h-11 rounded-full bg-surface-container-high font-label-md text-label-md text-primary"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={actionId === banTarget.id}
                onClick={banReportedUser}
                className="h-11 rounded-full bg-error font-label-md text-label-md text-on-error disabled:opacity-50"
              >
                {actionId === banTarget.id ? 'Banning…' : 'Confirm ban'}
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
