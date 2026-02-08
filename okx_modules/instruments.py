class InstrumentCache:
    """Fetches /api/v5/public/instruments, builds instId <-> instIdCode map."""

    def __init__(self, rest_client):
        self.client = rest_client
        self._map = {}
        self._instruments = {}
        self._loaded_types = set()

    def load(self, inst_type: str):
        """Fetch instruments for a given type and cache them."""
        if inst_type in self._loaded_types:
            return
        data = self.client.get("/api/v5/public/instruments", instType=inst_type)
        for inst in data:
            inst_id = inst["instId"]
            self._map[inst_id] = inst.get("instIdCode")
            self._instruments[inst_id] = inst
        self._loaded_types.add(inst_type)

    def _guess_type(self, inst_id: str) -> str:
        """Guess instrument type from ID format."""
        if "-SWAP" in inst_id:
            return "SWAP"
        parts = inst_id.split("-")
        if len(parts) == 2:
            return "SPOT"
        if len(parts) >= 3:
            return "FUTURES"
        return "SPOT"

    def get_code(self, inst_id: str):
        """Get instIdCode for a given instId."""
        if inst_id not in self._map:
            self.load(self._guess_type(inst_id))
        return self._map.get(inst_id)

    def get_instrument(self, inst_id: str) -> dict:
        """Get full instrument data."""
        if inst_id not in self._instruments:
            self.load(self._guess_type(inst_id))
        return self._instruments.get(inst_id)

    def list_instruments(self, inst_type: str) -> list:
        """List all instruments for a given type."""
        self.load(inst_type)
        return [v for v in self._instruments.values() if v.get("instType") == inst_type]
