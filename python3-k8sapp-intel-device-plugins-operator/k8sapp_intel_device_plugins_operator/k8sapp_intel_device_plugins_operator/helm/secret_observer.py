#
# Copyright (c) 2024 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#
from k8sapp_intel_device_plugins_operator.common import constants as app_constants
from sysinv.common import exception
from sysinv.helm import base


class SecretObserverHelm(base.BaseHelm):
    """Class to encapsulate helm operations for the secret observer chart"""
    SUPPORTED_NAMESPACES = base.BaseHelm.SUPPORTED_NAMESPACES + \
        [app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR]
    SUPPORTED_APP_NAMESPACES = {
        app_constants.HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR:
            base.BaseHelm.SUPPORTED_NAMESPACES +
            [app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR],
    }
    CHART = app_constants.HELM_CHART_SECRET_OBSERVER
    HELM_RELEASE = app_constants.HELM_CHART_SECRET_OBSERVER_RELEASE
    SERVICE_NAME = app_constants.HELM_CHART_SECRET_OBSERVER

    def get_namespaces(self):
        return self.SUPPORTED_NAMESPACES

    def get_overrides(self, namespace=None):
        overrides = {
            app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR: {}
        }

        if namespace in self.SUPPORTED_NAMESPACES:
            return overrides[namespace]
        elif namespace:
            raise exception.InvalidHelmNamespace(
                chart=self.CHART, namespace=namespace)
        else:
            return overrides
