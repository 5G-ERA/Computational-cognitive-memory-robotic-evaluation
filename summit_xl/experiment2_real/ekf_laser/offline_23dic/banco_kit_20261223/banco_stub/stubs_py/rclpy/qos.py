class QoSProfile(object):
    def __init__(self, **k):
        self.__dict__.update(k)


class DurabilityPolicy(object):
    TRANSIENT_LOCAL = 'transient_local'; VOLATILE = 'volatile'


class ReliabilityPolicy(object):
    RELIABLE = 'reliable'; BEST_EFFORT = 'best_effort'


class HistoryPolicy(object):
    KEEP_LAST = 'keep_last'


qos_profile_sensor_data = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
