import { index, route, type RouteConfig } from "@react-router/dev/routes";

export default [
  index("home.tsx"),
  route("check", "check.tsx"),
  route("adjust", "adjust.tsx"),
  route("register", "register.tsx"),
] satisfies RouteConfig;
