#
# Copyright (c) 2024 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#

# Application Name
HELM_APP_INTEL_DEVICE_PLUGINS_OPERATOR = 'intel-device-plugins-operator'

# Namespace to deploy the application
HELM_NS_INTEL_DEVICE_PLUGINS_OPERATOR = 'intel-device-plugins-operator'

# Chart name
HELM_CHART_INTEL_DEVICE_PLUGINS_OPERATOR = 'intel-device-plugins-operator'

# Helm: Supported charts:
HELM_CHART_INTEL_DEVICE_PLUGINS_DSA = 'intel-device-plugins-dsa'
HELM_CHART_INTEL_DEVICE_PLUGINS_GPU = 'intel-device-plugins-gpu'
HELM_CHART_INTEL_DEVICE_PLUGINS_QAT = 'intel-device-plugins-qat'
HELM_CHART_SECRET_OBSERVER = 'secret-observer'
HELM_CHART_SECRET_OBSERVER_RELEASE = 'intel-device-plugins-secret-observer'

# Label
HELM_COMPONENT_LABEL_INTEL_DEVICE_PLUGINS_OPERATOR = 'app.starlingx.io/component'
HELM_COMPONENT_SUPPORTED_LABELS = ('platform', 'application')

HELM_NFD_REQUIRED_PARAM = 'nfd-required'

# These parameters refer to the Node Feature Discovery (NFD) application.
# They should be kept in sync.
# https://opendev.org/starlingx/app-node-feature-discovery.
HELM_APP_NFD = 'node-feature-discovery'
HELM_NS_NFD = 'node-feature-discovery'
HELM_CHART_NFD = 'node-feature-discovery'
