"""Контракт обмена сообщениями (дублируется в сервисах — без общей библиотеки)."""

EXCHANGE_EVENTS = "realestate.events"
QUEUE_PROPERTY_RPC = "property.rpc.get"
ROUTING_PROPERTY_PUBLISHED = "property.published"
ROUTING_DEAL_CREATED = "deal.created"
QUEUE_DEAL_PROPERTY_EVENTS = "deal.integration.property"