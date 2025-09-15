#
# Copyright (c) 2023-2025 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#
# All Rights Reserved.
#

""" System inventory App lifecycle operator."""

from k8sapp_intel_device_plugins_operator.common import constants as app_constants
from oslo_log import log as logging
from sysinv.common import constants
from sysinv.common import exception
from sysinv.common import kubernetes
from sysinv.common import utils as cutils
from sysinv.helm import lifecycle_base as base
from sysinv.helm import lifecycle_utils
from sysinv.helm.lifecycle_constants import LifecycleConstants
import yaml

LOG = logging.getLogger(__name__)


class IntelDevicePluginsAppLifecycleOperator(base.AppLifecycleOperator):
    """Class for app lifecycle management of app-intel-device-plugins."""

    def app_lifecycle_actions(self, context, conductor_obj, app_op, app, hook_info):
        """
        Perform lifecycle actions for an operation.

        :param context: request context, can be None
        :param conductor_obj: conductor object, can be None
        :param app_op: AppOperator object
        :param app: AppOperator.Application object
        :param hook_info: LifecycleHookInfo object

        """
        # Semantic Check
        if (hook_info.lifecycle_type == LifecycleConstants.APP_LIFECYCLE_TYPE_SEMANTIC_CHECK
                and hook_info.operation == constants.APP_APPLY_OP
                and hook_info.relative_timing == LifecycleConstants.APP_LIFECYCLE_TIMING_PRE):
            return self._pre_semantic_check(app, app_op)

        # Update Request
        if (hook_info.lifecycle_type ==
                LifecycleConstants.APP_LIFECYCLE_TYPE_RESOURCE
                and hook_info.operation == constants.APP_UPDATE_OP
                and hook_info.relative_timing ==
                LifecycleConstants.APP_LIFECYCLE_TIMING_PRE):
            return self._pre_update(app)

        if hook_info.lifecycle_type == LifecycleConstants.APP_LIFECYCLE_TYPE_FLUXCD_REQUEST:
            if hook_info.operation == constants.APP_APPLY_OP:
                if hook_info.relative_timing == LifecycleConstants.APP_LIFECYCLE_TIMING_POST:
                    lifecycle_utils.create_local_registry_secrets(app_op, app, hook_info)
                    lifecycle_utils.add_pod_security_admission_controller_labels(
                        app_op, app, hook_info)
                    self.post_apply(app)
                    return self._update_component_label(app_op, app)
            elif hook_info.operation == constants.APP_REMOVE_OP and \
                    hook_info.relative_timing == LifecycleConstants.APP_LIFECYCLE_TIMING_POST:
                return lifecycle_utils.delete_local_registry_secrets(app_op, app, hook_info)

        super(IntelDevicePluginsAppLifecycleOperator, self).app_lifecycle_actions(
            context, conductor_obj, app_op, app, hook_info
        )

    def _pre_semantic_check(self, app, app_op):
        LOG.debug(f"Executing pre_semantic_check for {app.name} app")

        dbapi = app_op._dbapi
        try:
            nfd_kube_app = dbapi.kube_app_get(app_constants.HELM_APP_NFD)
            LOG.info("Node Feature Discovery (NFD) Application found - "
                     f"Version: {nfd_kube_app.app_version} - "
                     "Status: {nfd_kube_app.status}")

            nfd_installed = nfd_kube_app.status == constants.APP_APPLY_SUCCESS

        except exception.KubeAppNotFound:
            nfd_installed = False

        if not nfd_installed:
            if self._is_nfd_required(app_op):
                raise exception.LifecycleSemanticCheckException(
                    "Node Feature Discovery (NFD) Application is required.")

    def _is_nfd_required(self, app_op):

        """Checks the state of the parameter that controls whether the NFD
        application is required

        :param app_op: app_op
        :return True if enabled otherwise False
        """
        val = True

        try:
            dbapi_instance = app_op._dbapi
            app = dbapi_instance.kube_app_get(
                app_constants.HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR)
            db_app_id = dbapi_instance.kube_app_get(app.name).id
            charts = self._get_charts_enabled(dbapi_instance, db_app_id)

            for chart in charts:
                # Loading user-overrides
                user_overrides = chart['user_overrides']
                if user_overrides:
                    dict_chart_overrides = yaml.safe_load(user_overrides)
                    value = dict_chart_overrides.get(app_constants.HELM_NFD_REQUIRED_PARAM)
                    if isinstance(value, bool):
                        if not value:
                            raise exception.LifecycleSemanticCheckException(
                                "Node Feature Discovery (NFD) Application is required and "
                                f"{app_constants.HELM_NFD_REQUIRED_PARAM} must be True.")
                    else:
                        LOG.error(f"The value of parameter "
                            f"{app_constants.HELM_NFD_REQUIRED_PARAM} must be "
                            "true or false.")

        except exception.KubeAppNotFound as e:
            LOG.error("Failed to access app info "
                      f"{app_constants.HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR}: "
                      f"{e}")

        except exception.HelmOverrideNotFound as e:
            LOG.error("Failed to access user overrides from chart "
                      f"{app_constants.HELM_CHART_INTEL_DEVICE_PLUGINS_OPERATOR}: "
                      f"{e}")

        return val

    def _update_component_label(self, app_op, app):
        """
        Adding component label in namespace.

        :param app_op: AppOperator object
        :param app: AppOperator.Application object

        """
        component_constant = app_constants.HELM_COMPONENT_LABEL_INTEL_DEVICE_PLUGINS_OPERATOR

        user_overrides = self._get_user_overrides(app._kube_app, app_op._dbapi)

        component_label = user_overrides.get(component_constant, 'platform')

        if component_label in ['application', 'platform']:
            # Get namespace attributes
            k8s_client_core = app_op._kube._get_kubernetesclient_core()
            namespace = k8s_client_core.read_namespace(
                app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR)

            # Previous value
            previous_component_label = namespace.metadata.labels.get(
                component_constant)

            # Set label in namespace
            namespace.metadata.labels.update(
                {
                    component_constant:
                    component_label
                })
            app_op._kube.kube_patch_namespace(
                app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR,
                namespace)

            # Restarts all pods in namespace if label has changed
            if (previous_component_label is None or
                    previous_component_label != component_label):
                self._delete_pods(app_op, k8s_client_core)

        else:
            raise ValueError(f"Value {component_label} for label:namespace "
                             f"{component_constant}: {component_label}"
                             " is not supported")

    def _get_charts_enabled(self, dbapi_instance, db_app_id):
        # Listing all helm charts from db_app_id
        overrides = dbapi_instance.helm_override_get_all(
            app_id=db_app_id
        )
        # Getting only charts enabled
        charts = [{
                    "name": i.name,
                    "user_overrides": i.user_overrides,
                    "system_overrides": i.system_overrides
                  } for i in overrides if i.system_overrides['enabled'] is True]
        return charts

    def _get_user_overrides(self, kube_app, dbapi):
        """Get user overrides from db

        :param kube_app: Kubernetes Application instance
        :param dbapi: dbapi
        :return User overrides in dict format
        """
        user_overrides = {}

        overrides = dbapi.helm_override_get(
            kube_app.id,
            app_constants.HELM_CHART_INTEL_DEVICE_PLUGINS_OPERATOR,
            app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR)

        if overrides.user_overrides:
            user_overrides = yaml.safe_load(overrides.user_overrides)

        return user_overrides

    def _delete_pods(self, app_op, k8s_client_core):
        """Delete all pods within the application namespace

        :param app_op: AppOperator object
        :param k8s_client_core: Kubernetes client object
        """
        try:
            # pod list
            pods = k8s_client_core.list_namespaced_pod(
                app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR)

            # On namespace label change, delete pods to force restart
            for pod in pods.items:
                app_op._kube.kube_delete_pod(
                    name=pod.metadata.name,
                    namespace=app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR,
                    grace_periods_seconds=0
                )

        except Exception:
            LOG.error("Failed to delete pods in namespace %s",
                      app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR)

    def _pre_update(self, app):
        """Pre update actions

        :param app: AppOperator.Application object
        """
        if app.status == constants.APP_APPLY_SUCCESS:
            return
        LOG.info(f"Running {app.name} app update to {app.version} version")

        try:
            cmd = [
                "kubectl",
                "--kubeconfig",
                kubernetes.KUBERNETES_ADMIN_CONF,
                "get",
                "crds",
                "-o",
                "name",
                "--request-timeout=30s"
            ]
            stdout, stderr = cutils.trycmd(*cmd)

            # Filter and delete matching CRDs
            if stdout:
                crds = [
                    crd.strip() for crd in stdout.splitlines()
                    if "intel" in crd and any(k in crd for k in ["qat", "dsa",
                                                                 "gpu"])
                ]
                for crd in crds:
                    delete_cmd = [
                        "kubectl",
                        "--kubeconfig",
                        kubernetes.KUBERNETES_ADMIN_CONF,
                        "delete",
                        crd,
                        "--request-timeout=30s"
                    ]
                    d_stdout, d_stderr = cutils.trycmd(*delete_cmd)
                    LOG.info(f"Deleted CRD: {crd}, stdout={d_stdout}, \
                             stderr={d_stderr}, cmd={delete_cmd}")
        except Exception as ex:
            LOG.error("Failed to delete the crds" f"{ex}")

    def post_apply(self, app):
        """post apply actions to set the cpu request to 0

        :param app: AppOperator.Application object
        """
        LOG.info(f"Running {app.name} post apply to {app.version} version")
        patch = '[{"op":"replace",' \
                '"path":"/spec/template/spec/containers/0/resources/requests",' \
                '"value":{"cpu":"0m","memory":"0Mi"}}]'

        try:
            # Get all daemonsets in the intel-device-plugins-operator namespace
            cmd = [
                "kubectl",
                "--kubeconfig",
                kubernetes.KUBERNETES_ADMIN_CONF,
                "-n", app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR,
                "get",
                "daemonset",
                "-o", "name",
                "--request-timeout=30s"
            ]
            stdout, stderr = cutils.trycmd(*cmd)
            if stderr and not stdout:
                LOG.error(f"Failed to list daemonsets: {stderr}")
                return

            daemonsets = stdout.splitlines()
            if not daemonsets:
                LOG.warning("No daemonsets found in "
                            f"{app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR} namespace")
                return
            # Loop through each daemonset and patch cpu request
            for ds in daemonsets:
                patch_cmd = [
                    "kubectl",
                    "--kubeconfig",
                    kubernetes.KUBERNETES_ADMIN_CONF,
                    "-n", app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR,
                    "patch",
                    ds,
                    "--type=json",
                    f"-p={patch}",
                    "--request-timeout=30s"
                ]
                p_stdout, p_stderr = cutils.trycmd(*patch_cmd)
                LOG.info(f"{app.name} app: patched {ds}, stdout={p_stdout}, stderr={p_stderr}")
        except Exception as ex:
            LOG.error(f"Failed to apply the cpu request: {ex}")
