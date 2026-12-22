export type OrganizationRole = "OWNER" | "ADMIN" | "MEMBER";

export interface User {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  created_at: string;
  role?: OrganizationRole | null;
}

export interface OrganizationMember {
  id: string;
  user_id: string;
  name: string;
  email: string;
  role: OrganizationRole;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export type IntegrationProvider = "zoho_crm" | "jira" | "webhook";
export type IntegrationStatus = "CONNECTED" | "DISCONNECTED" | "ERROR";

export interface Integration {
  id: string;
  organization_id: string;
  provider: IntegrationProvider;
  name: string;
  status: IntegrationStatus;
  config: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export type WorkflowStatus = "DRAFT" | "ACTIVE" | "PAUSED";

export interface Workflow {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  status: WorkflowStatus;
  definition: Record<string, unknown>;
  version: number;
  created_at: string;
  updated_at: string;
}

export type ExecutionStatus =
  | "PENDING"
  | "RUNNING"
  | "SUCCESS"
  | "FAILED"
  | "RETRYING"
  | "CANCELLED";

export interface ExecutionStep {
  id: string;
  step_index: number;
  step_name: string;
  action_type: string;
  status: "PENDING" | "RUNNING" | "SUCCESS" | "FAILED";
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface WorkflowExecution {
  id: string;
  organization_id: string;
  workflow_id: string;
  event_id: string | null;
  status: ExecutionStatus;
  trigger_payload: Record<string, unknown>;
  attempt_count: number;
  max_attempts: number;
  next_retry_at: string | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface WorkflowExecutionDetail extends WorkflowExecution {
  steps: ExecutionStep[];
}

export interface DashboardSummary {
  total_workflows: number;
  active_workflows: number;
  total_executions: number;
  successful_executions: number;
  failed_executions: number;
  retrying_executions: number;
  connected_integrations: number;
  recent_executions: WorkflowExecution[];
}

export interface AuditLog {
  id: string;
  organization_id: string;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface WebhookIngestResponse {
  event_id: string;
  status: string;
  triggered_executions: string[];
}
