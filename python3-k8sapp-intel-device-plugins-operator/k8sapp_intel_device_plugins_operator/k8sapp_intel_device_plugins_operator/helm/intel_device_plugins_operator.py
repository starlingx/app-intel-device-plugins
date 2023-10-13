#
# Copyright (c) 2023 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#

from sysinv.common import exception
from sysinv.helm import base

from k8sapp_intel_device_plugins_operator.common import constants as app_constants
from oslo_log import log as logging

LOG = logging.getLogger(__name__)


class IntelDevicePluginsOperatorHelm(base.BaseHelm):
    """Class to encapsulate helm operations for the intel-device-plugins-operator chart."""

    SUPPORTED_NAMESPACES = base.BaseHelm.SUPPORTED_NAMESPACES + \
        [app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR]
    SUPPORTED_APP_NAMESPACES = {
        app_constants.HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR:
            base.BaseHelm.SUPPORTED_NAMESPACES +
            [app_constants.HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR],
    }

    CHART = app_constants.HELM_CHART_INTEL_DEVICE_PLUGINS_OPERATOR

    SERVICE_NAME = app_constants.HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR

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
