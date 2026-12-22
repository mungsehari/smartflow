import type {
  AuditLog,
  DashboardSummary,
  ExecutionStatus,
  Integration,
  IntegrationProvider,
  Organization,
  OrganizationMember,
  TokenResponse,
  User,
  WebhookIngestResponse,
  Workflow,
  WorkflowExecution,
  WorkflowExecutionDetail,
} from "@/types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const ACCESS_TOKEN_KEY = "smartflow_access_token";
const REFRESH_TOKEN_KEY = "smartflow_refresh_token";
const ACTIVE_ORG_KEY = "smartflow_active_org_id";

export function getTokens(): {
  accessToken: string | null;
  refreshToken: string | null;
} {
  if (typeof window === "undefined") {
    return { accessToken: null, refreshToken: null };
  }
  return {
    accessToken: localStorage.getItem(ACCESS_TOKEN_KEY),
    refreshToken: localStorage.getItem(REFRESH_TOKEN_KEY),
  };
}

export function setTokens(tokens: TokenResponse): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(ACTIVE_ORG_KEY);
}

export function getActiveOrgId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ACTIVE_ORG_KEY);
}

export function setActiveOrgId(orgId: string): void {
  localStorage.setItem(ACTIVE_ORG_KEY, orgId);
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  orgId?: string | null,
  retry = true
): Promise<T> {
  const { accessToken, refreshToken } = getTokens();
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (orgId) {
    headers.set("X-Organization-Id", orgId);
  }

  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retry && refreshToken) {
    const refreshRes = await fetch(`${API_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (refreshRes.ok) {
      const newTokens: TokenResponse = await refreshRes.json();
      setTokens(newTokens);
      return request<T>(path, options, orgId, false);
    }
    clearTokens();
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail[0]?.msg) {
        message = data.detail[0].msg;
      }
    } catch {
      // ignore
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

export const api = {
  register(payload: { name: string; email: string; password: string }) {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }) {
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  logout() {
    clearTokens();
  },

  getMe() {
    return request<User>("/users/me");
  },

  listOrganizations() {
    return request<Organization[]>("/organizations");
  },

  createOrganization(payload: { name: string; slug?: string }) {
    return request<Organization>("/organizations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listMembers(organizationId: string) {
    return request<OrganizationMember[]>(
      `/organizations/${organizationId}/members`
    );
  },

  // Integrations
  listIntegrations(orgId: string) {
    return request<Integration[]>("/integrations", {}, orgId);
  },

  connectIntegration(
    orgId: string,
    payload: { provider: IntegrationProvider; name?: string; mode?: string }
  ) {
    return request<Integration>(
      "/integrations/connect",
      { method: "POST", body: JSON.stringify(payload) },
      orgId
    );
  },

  disconnectIntegration(orgId: string, integrationId: string) {
    return request<void>(
      `/integrations/${integrationId}`,
      { method: "DELETE" },
      orgId
    );
  },

  // Workflows
  listWorkflows(orgId: string) {
    return request<Workflow[]>("/workflows", {}, orgId);
  },

  createWorkflow(
    orgId: string,
    payload: {
      name: string;
      description?: string;
      definition: Record<string, unknown>;
    }
  ) {
    return request<Workflow>(
      "/workflows",
      { method: "POST", body: JSON.stringify(payload) },
      orgId
    );
  },

  activateWorkflow(orgId: string, workflowId: string) {
    return request<Workflow>(
      `/workflows/${workflowId}/activate`,
      { method: "POST" },
      orgId
    );
  },

  deactivateWorkflow(orgId: string, workflowId: string) {
    return request<Workflow>(
      `/workflows/${workflowId}/deactivate`,
      { method: "POST" },
      orgId
    );
  },

  testWorkflow(
    orgId: string,
    workflowId: string,
    payload?: Record<string, unknown>,
    inline = true
  ) {
    return request<WorkflowExecution>(
      `/workflows/${workflowId}/test?inline=${inline}`,
      {
        method: "POST",
        body: JSON.stringify({ payload: payload || { lead: { id: "lead_test", name: "Rahul Sharma", email: "rahul@example.com", source: "Website" } } }),
      },
      orgId
    );
  },

  // Webhooks (simulator)
  simulateZohoWebhook(
    integrationId: string,
    payload: { event_key?: string; event_type?: string; lead: Record<string, unknown> },
    inline = true
  ) {
    return request<WebhookIngestResponse>(
      `/webhooks/zoho/${integrationId}?inline=${inline}`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },

  // Executions
  listExecutions(orgId: string, statusFilter?: ExecutionStatus) {
    const q = statusFilter ? `?status=${statusFilter}` : "";
    return request<WorkflowExecution[]>(`/executions${q}`, {}, orgId);
  },

  getExecution(orgId: string, executionId: string) {
    return request<WorkflowExecutionDetail>(
      `/executions/${executionId}`,
      {},
      orgId
    );
  },

  retryExecution(orgId: string, executionId: string, inline = true) {
    return request<WorkflowExecution>(
      `/executions/${executionId}/retry?inline=${inline}`,
      { method: "POST" },
      orgId
    );
  },

  // Dashboard & Audit
  getDashboardSummary(orgId: string) {
    return request<DashboardSummary>("/dashboard/summary", {}, orgId);
  },

  listAuditLogs(orgId: string) {
    return request<AuditLog[]>("/audit-logs", {}, orgId);
  },
};
