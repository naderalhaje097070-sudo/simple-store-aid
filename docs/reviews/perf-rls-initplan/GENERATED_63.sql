ALTER POLICY "owners delete couriers" ON public.couriers USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners insert couriers" ON public.couriers WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners update couriers" ON public.couriers USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners delete customers" ON public.customers USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff insert customers" ON public.customers WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff update customers" ON public.customers USING (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners delete day_closes" ON public.day_closes USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners insert day_closes" ON public.day_closes WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners update day_closes" ON public.day_closes USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "Service role can insert send log" ON public.email_send_log WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can read send log" ON public.email_send_log USING (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can update send log" ON public.email_send_log USING (((SELECT auth.role()) = 'service_role'::text)) WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can manage send state" ON public.email_send_state USING (((SELECT auth.role()) = 'service_role'::text)) WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can insert tokens" ON public.email_unsubscribe_tokens WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can mark tokens as used" ON public.email_unsubscribe_tokens USING (((SELECT auth.role()) = 'service_role'::text)) WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can read tokens" ON public.email_unsubscribe_tokens USING (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "owners delete expenses" ON public.expenses USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners insert expenses" ON public.expenses WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners update expenses" ON public.expenses USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owner reads tenant audit log" ON public.financial_audit_log USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners delete order_items" ON public.order_items USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff insert order_items" ON public.order_items WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff update order_items" ON public.order_items USING (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners delete orders" ON public.orders USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff insert orders" ON public.orders WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff update orders" ON public.orders USING (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners delete payments" ON public.payments USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff insert payments" ON public.payments WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "staff update payments" ON public.payments USING (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_staff_or_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY self_read_platform_admins ON public.platform_admins USING ((user_id = (SELECT auth.uid())));
ALTER POLICY "owners delete products" ON public.products USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners insert products" ON public.products WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "owners update products" ON public.products USING (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id))) WITH CHECK (((tenant_id = public.current_tenant_id()) AND public.has_owner_role((SELECT auth.uid()), tenant_id)));
ALTER POLICY "users read own profile" ON public.profiles USING ((id = (SELECT auth.uid())));
ALTER POLICY "users update own profile" ON public.profiles USING ((id = (SELECT auth.uid()))) WITH CHECK (((id = (SELECT auth.uid())) AND ((NOT (tenant_id IS DISTINCT FROM ( SELECT p.tenant_id
   FROM public.profiles p
  WHERE (p.id = (SELECT auth.uid()))))) OR (EXISTS ( SELECT 1
   FROM public.tenants t
  WHERE ((t.id = profiles.tenant_id) AND (t.owner_user_id = (SELECT auth.uid()))))))));
ALTER POLICY "Service role manages subscriptions" ON public.subscriptions USING (((SELECT auth.role()) = 'service_role'::text)) WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Users can view their tenant subscription" ON public.subscriptions USING ((tenant_id IN ( SELECT profiles.tenant_id
   FROM public.profiles
  WHERE (profiles.id = (SELECT auth.uid())))));
ALTER POLICY "Service role can insert suppressed emails" ON public.suppressed_emails WITH CHECK (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "Service role can read suppressed emails" ON public.suppressed_emails USING (((SELECT auth.role()) = 'service_role'::text));
ALTER POLICY "owners delete their tenant" ON public.tenants USING ((owner_user_id = (SELECT auth.uid())));
ALTER POLICY "owners read their tenant" ON public.tenants USING (((owner_user_id = (SELECT auth.uid())) OR (id = public.current_tenant_id())));
ALTER POLICY "owners update their tenant" ON public.tenants USING ((owner_user_id = (SELECT auth.uid()))) WITH CHECK ((owner_user_id = (SELECT auth.uid())));
ALTER POLICY "users create their own tenant" ON public.tenants WITH CHECK ((owner_user_id = (SELECT auth.uid())));
