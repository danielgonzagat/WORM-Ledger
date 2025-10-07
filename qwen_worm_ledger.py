#!/usr/bin/env python3
"""
WORM Ledger - Write Once Read Many
Registro imutável de todas as operações do sistema
"""
import json, hashlib, time, os, logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class LedgerEntry:
    timestamp: str
    operation_id: str
    operation_type: str
    command: str
    result: Dict[str, Any]
    safety_gates_result: Dict[str, Any]
    hash: str
    previous_hash: str
    signature: str
    metadata: Dict[str, Any]

class WORMLedger:
    """WORM Ledger - Sistema de registro imutável"""
    
    def __init__(self, ledger_path: str = "/root/qwen_worm_ledger.json"):
        self.ledger_path = ledger_path
        self.entries: List[LedgerEntry] = []
        self.current_hash = "genesis_hash"
        self.logger = logging.getLogger(__name__)
        
        # Carregar ledger existente
        self._load_ledger()
        
    def _load_ledger(self):
        """Carrega ledger existente"""
        if os.path.exists(self.ledger_path):
            try:
                with open(self.ledger_path, 'r') as f:
                    data = json.load(f)
                    self.entries = [LedgerEntry(**entry) for entry in data.get("entries", [])]
                    self.current_hash = data.get("current_hash", "genesis_hash")
                self.logger.info(f"Ledger carregado: {len(self.entries)} entradas")
            except Exception as e:
                self.logger.error(f"Erro ao carregar ledger: {e}")
                self.entries = []
                self.current_hash = "genesis_hash"
        else:
            self.logger.info("Ledger novo criado")
    
    def _save_ledger(self):
        """Salva ledger no disco"""
        try:
            data = {
                "entries": [asdict(entry) for entry in self.entries],
                "current_hash": self.current_hash,
                "last_updated": datetime.now().isoformat(),
                "total_entries": len(self.entries)
            }
            
            with open(self.ledger_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            self.logger.info(f"Ledger salvo: {len(self.entries)} entradas")
        except Exception as e:
            self.logger.error(f"Erro ao salvar ledger: {e}")
    
    def _calculate_hash(self, entry_data: str) -> str:
        """Calcula hash SHA-256 da entrada"""
        return hashlib.sha256(entry_data.encode()).hexdigest()
    
    def _generate_signature(self, entry: LedgerEntry) -> str:
        """Gera assinatura digital da entrada"""
        # Simular assinatura digital
        signature_data = f"{entry.timestamp}{entry.operation_id}{entry.command}{entry.hash}"
        return hashlib.sha256(signature_data.encode()).hexdigest()
    
    def add_entry(self, 
                  operation_type: str,
                  command: str,
                  result: Dict[str, Any],
                  safety_gates_result: Dict[str, Any],
                  metadata: Optional[Dict[str, Any]] = None) -> str:
        """Adiciona nova entrada ao ledger"""
        
        # Gerar ID único da operação
        operation_id = f"op_{int(time.time() * 1000000)}"
        
        # Criar entrada
        entry = LedgerEntry(
            timestamp=datetime.now().isoformat(),
            operation_id=operation_id,
            operation_type=operation_type,
            command=command,
            result=result,
            safety_gates_result=safety_gates_result,
            hash="",  # Será calculado
            previous_hash=self.current_hash,
            signature="",  # Será calculado
            metadata=metadata or {}
        )
        
        # Calcular hash da entrada
        entry_data = json.dumps({
            "timestamp": entry.timestamp,
            "operation_id": entry.operation_id,
            "operation_type": entry.operation_type,
            "command": entry.command,
            "result": entry.result,
            "safety_gates_result": entry.safety_gates_result,
            "previous_hash": entry.previous_hash,
            "metadata": entry.metadata
        }, sort_keys=True)
        
        entry.hash = self._calculate_hash(entry_data)
        entry.signature = self._generate_signature(entry)
        
        # Adicionar ao ledger
        self.entries.append(entry)
        self.current_hash = entry.hash
        
        # Salvar ledger
        self._save_ledger()
        
        self.logger.info(f"Nova entrada adicionada: {operation_id}")
        return operation_id
    
    def verify_integrity(self) -> bool:
        """Verifica integridade do ledger"""
        if not self.entries:
            return True
        
        for i, entry in enumerate(self.entries):
            # Verificar hash da entrada
            entry_data = json.dumps({
                "timestamp": entry.timestamp,
                "operation_id": entry.operation_id,
                "operation_type": entry.operation_type,
                "command": entry.command,
                "result": entry.result,
                "safety_gates_result": entry.safety_gates_result,
                "previous_hash": entry.previous_hash,
                "metadata": entry.metadata
            }, sort_keys=True)
            
            calculated_hash = self._calculate_hash(entry_data)
            if calculated_hash != entry.hash:
                self.logger.error(f"Hash inválido na entrada {i}: {entry.operation_id}")
                return False
            
            # Verificar cadeia de hashes
            if i > 0:
                if entry.previous_hash != self.entries[i-1].hash:
                    self.logger.error(f"Cadeia de hashes quebrada na entrada {i}: {entry.operation_id}")
                    return False
        
        self.logger.info("Integridade do ledger verificada com sucesso")
        return True
    
    def get_entries(self, 
                   operation_type: Optional[str] = None,
                   limit: Optional[int] = None,
                   since: Optional[str] = None) -> List[LedgerEntry]:
        """Recupera entradas do ledger com filtros"""
        filtered_entries = self.entries.copy()
        
        if operation_type:
            filtered_entries = [e for e in filtered_entries if e.operation_type == operation_type]
        
        if since:
            filtered_entries = [e for e in filtered_entries if e.timestamp >= since]
        
        if limit:
            filtered_entries = filtered_entries[-limit:]
        
        return filtered_entries
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas do ledger"""
        if not self.entries:
            return {
                "total_entries": 0,
                "operation_types": {},
                "date_range": {},
                "integrity_status": "verified"
            }
        
        # Contar tipos de operação
        operation_types = {}
        for entry in self.entries:
            op_type = entry.operation_type
            operation_types[op_type] = operation_types.get(op_type, 0) + 1
        
        # Calcular range de datas
        timestamps = [entry.timestamp for entry in self.entries]
        date_range = {
            "first_entry": min(timestamps),
            "last_entry": max(timestamps),
            "total_days": len(set([ts.split('T')[0] for ts in timestamps]))
        }
        
        return {
            "total_entries": len(self.entries),
            "operation_types": operation_types,
            "date_range": date_range,
            "integrity_status": "verified" if self.verify_integrity() else "compromised",
            "current_hash": self.current_hash
        }
    
    def export_ledger(self, export_path: str) -> bool:
        """Exporta ledger completo para arquivo"""
        try:
            data = {
                "ledger_info": {
                    "export_timestamp": datetime.now().isoformat(),
                    "total_entries": len(self.entries),
                    "current_hash": self.current_hash
                },
                "entries": [asdict(entry) for entry in self.entries]
            }
            
            with open(export_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            self.logger.info(f"Ledger exportado para: {export_path}")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao exportar ledger: {e}")
            return False

if __name__ == "__main__":
    # Teste do WORM Ledger
    ledger = WORMLedger()
    
    # Adicionar algumas entradas de teste
    test_entries = [
        {
            "operation_type": "command_execution",
            "command": "ls -la /root",
            "result": {"success": True, "stdout": "test output"},
            "safety_gates_result": {"approved": True, "risk_level": 0.1}
        },
        {
            "operation_type": "safety_validation",
            "command": "rm -rf /",
            "result": {"success": False, "error": "blocked by safety gates"},
            "safety_gates_result": {"approved": False, "risk_level": 0.9}
        }
    ]
    
    for entry_data in test_entries:
        operation_id = ledger.add_entry(**entry_data)
        print(f"Entrada adicionada: {operation_id}")
    
    # Verificar integridade
    print(f"Integridade verificada: {ledger.verify_integrity()}")
    
    # Mostrar estatísticas
    stats = ledger.get_statistics()
    print(f"Estatísticas: {json.dumps(stats, indent=2)}")
