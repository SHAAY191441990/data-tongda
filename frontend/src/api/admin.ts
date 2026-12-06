import client from './client';

export interface UserItem {
  id: string;
  username: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface UserListResponse {
  items: UserItem[];
  total: number;
}

export async function getUserList(): Promise<UserListResponse> {
  const { data } = await client.get('/admin/users');
  return data;
}

export async function createUser(params: {
  username: string;
  password: string;
  role: string;
}): Promise<{ id: string; message: string }> {
  const { data } = await client.post('/admin/users', params);
  return data;
}

export async function updateUserRole(userId: string, role: string): Promise<{ message: string }> {
  const { data } = await client.put(`/admin/users/${userId}/role`, { role });
  return data;
}

export async function updateUserStatus(userId: string, isActive: boolean): Promise<{ message: string }> {
  const { data } = await client.put(`/admin/users/${userId}/status`, { is_active: isActive });
  return data;
}
