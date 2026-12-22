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
