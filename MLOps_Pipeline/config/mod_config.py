"""
MOD System Configuration for AI92 Project
"""

MOD_ENTITY_CONFIG = {
    'MOD702': {
        'name': 'Customer Database',
        'description': 'Customer profiles and interactions',
        'data_type': 'structured',
        'update_frequency': 'real_time',
        'key_fields': ['customer_id', 'email', 'purchase_history'],
        'sensitive_data': True
    },
    'MOD80': {
        'name': 'Advertising Campaigns',
        'description': 'Paid advertising campaigns and performance',
        'data_type': 'structured',
        'update_frequency': 'hourly',
        'key_fields': ['campaign_id', 'ad_group', 'impressions', 'clicks', 'spend'],
        'submodules': ['MOD80.1', 'MOD80.2']
    },
    'MOD89': {
        'name': 'Social Media Posts',
        'description': 'Social media content and engagement metrics',
        'data_type': 'semi_structured',
        'update_frequency': 'real_time',
        'key_fields': ['post_id', 'platform', 'content', 'engagement_metrics']
    },
    'MOD60': {
        'name': 'Newsletters',
        'description': 'Email newsletter campaigns and performance',
        'data_type': 'structured',
        'update_frequency': 'daily',
        'key_fields': ['newsletter_id', 'subject', 'content', 'open_rate', 'click_rate']
    },
    'MOD61': {
        'name': 'Website Content',
        'description': 'Koloxo.com website content and updates',
        'data_type': 'semi_structured',
        'update_frequency': 'real_time',
        'key_fields': ['page_id', 'content', 'metadata', 'seo_data']
    },
    'MOD63': {
        'name': 'Product Catalog',
        'description': 'Product information and inventory',
        'data_type': 'structured',
        'update_frequency': 'daily',
        'key_fields': ['product_id', 'category', 'price', 'inventory', 'specifications']
    },
    'MOD84': {
        'name': 'Marketing Analytics',
        'description': 'Marketing performance reports and dashboards',
        'data_type': 'structured',
        'update_frequency': 'hourly',
        'key_fields': ['report_id', 'metrics', 'time_period', 'insights']
    },
    'MOD706': {
        'name': 'Sales Data',
        'description': 'Sales transactions and revenue data',
        'data_type': 'structured',
        'update_frequency': 'real_time',
        'key_fields': ['transaction_id', 'customer_id', 'product_id', 'amount', 'timestamp']
    },
    'MOD68': {
        'name': 'Market Research',
        'description': 'Competitor analysis and market trends',
        'data_type': 'unstructured',
        'update_frequency': 'weekly',
        'key_fields': ['research_id', 'topic', 'findings', 'sources']
    }
}

# Integration endpoints
MOD_API_ENDPOINTS = {
    'MOD1000': '/api/v1/mod1000/properties',
    'MOD56': '/api/v1/mod56/products',
    'MOD702': '/api/v1/mod702/customers',
    'MOD80': '/api/v1/mod80/campaigns',
    'MOD89': '/api/v1/mod89/posts',
    'MOD60': '/api/v1/mod60/newsletters',
    'MOD61': '/api/v1/mod61/content',
    'MOD63': '/api/v1/mod63/products',
    'MOD84': '/api/v1/mod84/analytics',
    'MOD706': '/api/v1/mod706/sales',
    'MOD68': '/api/v1/mod68/research'
}