from logging import getLogger

import ckan.plugins as p
import ckan.plugins.toolkit as toolkit
import ckanext.safeanonymization.helpers as helpers
from ckan.lib.plugins import DefaultTranslation

log = getLogger(__name__)


class AnonymizationPlugin(p.SingletonPlugin, DefaultTranslation):
    p.implements(p.IConfigurer)
    p.implements(p.ITemplateHelpers)
    p.implements(p.ITranslation)
    p.implements(p.IValidators)

    # IConfigurer
    def update_config(self, config_):
        toolkit.add_template_directory(config_, 'templates')
        toolkit.add_resource('static', 'safeanonymization')

    # ITemplateHelpers
    def get_helpers(self):
        return {
            'anonymization_config': helpers.anonymization_config,
            'anonymization_report': helpers.anonymization_report,
            'anonymization_columns': helpers.anonymization_columns,
            'anonymization_report_view': helpers.anonymization_report_view,
        }

    # IValidators
    def get_validators(self):
        return {
            'anonymization_reject_required': helpers.anonymization_reject_required,
            'anonymization_valid_report': helpers.anonymization_valid_report,
        }
