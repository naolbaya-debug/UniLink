/**
 * Admin endpoints
 * GET /admin/reports
 * POST /admin/resolve-report
 * POST /admin/ban-user
 */

export function createAdminEndpoints(client) {
  return {
    async getReports(status = 'open') {
      return client.get(`/admin/reports?status=${encodeURIComponent(status)}`);
    },

    async resolveReport(reportId) {
      return client.post('/admin/resolve-report', { report_id: reportId });
    },

    async banUser(userId) {
      return client.post('/admin/ban-user', { user_id: userId });
    },
  };
}
