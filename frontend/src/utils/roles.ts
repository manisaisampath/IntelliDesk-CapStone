import type { Role } from "../types/api";

const rolePriority: Role[] = [
  "administrator",
  "customer",
];

export function primaryRole(roles: Role[]): Role {
  return rolePriority.find((role) => roles.includes(role)) ?? "customer";
}
