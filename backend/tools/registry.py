import logging
import inspect
from typing import Dict, Any, List, Callable, Optional

logger = logging.getLogger(__name__)

class ToolSpec:
    def __init__(self,
                 name: str,
                 description: str,
                 category: str,
                 func: Callable,
                 input_schema: Optional[Dict[str, Any]] = None,
                 output_schema: Optional[Dict[str, Any]] = None):
        self.name = name
        self.description = description
        self.category = category  # "knowledge", "data", "analysis", "output"
        self.func = func
        self.input_schema = input_schema or {}
        self.output_schema = output_schema or {}

class ToolRegistry:
    """
    Centralized Tool Registry for Phase 2 Operations Agent.
    Allows discovery, schema generation, argument validation, and safe tool execution.
    """
    def __init__(self):
        self._tools: Dict[str, ToolSpec] = {}

    def register(self,
                 name: str,
                 description: str,
                 category: str,
                 func: Callable,
                 input_schema: Optional[Dict[str, Any]] = None,
                 output_schema: Optional[Dict[str, Any]] = None) -> Callable:
        spec = ToolSpec(
            name=name,
            description=description,
            category=category,
            func=func,
            input_schema=input_schema,
            output_schema=output_schema
        )
        self._tools[name] = spec
        logger.info(f"Registered tool '{name}' under category '{category}'.")
        return func

    def get_tool(self, name: str) -> Optional[ToolSpec]:
        return self._tools.get(name)

    def list_tools(self) -> List[Dict[str, Any]]:
        results = []
        for name, spec in self._tools.items():
            results.append({
                "name": spec.name,
                "description": spec.description,
                "category": spec.category,
                "input_schema": spec.input_schema,
                "output_schema": spec.output_schema
            })
        return results

    def get_tool_descriptions(self) -> str:
        return self.get_descriptions_formatted()

    def get_descriptions_formatted(self) -> str:
        lines = []
        for name, spec in self._tools.items():
            lines.append(f"- **{spec.name}** ({spec.category}): {spec.description}")
            if spec.input_schema:
                lines.append(f"  Inputs: {spec.input_schema}")
        return "\n".join(lines)

    def execute(self, name: str, **kwargs) -> Dict[str, Any]:
        """
        Executes a registered tool safely, performing input filtering and catching exceptions.
        """
        spec = self._tools.get(name)
        if not spec:
            err_msg = f"Tool '{name}' is not registered in the Tool Registry."
            logger.error(err_msg)
            return {"status": "error", "error": err_msg}

        try:
            # Filter kwargs to only those accepted by func signature
            sig = inspect.signature(spec.func)
            valid_kwargs = {}
            for param_name, param in sig.parameters.parameters.items() if hasattr(sig.parameters, "parameters") else sig.parameters.items():
                if param_name in kwargs:
                    valid_kwargs[param_name] = kwargs[param_name]
                elif param.kind == inspect.Parameter.VAR_KEYWORD:
                    valid_kwargs = kwargs
                    break

            result = spec.func(**valid_kwargs)
            return {
                "status": "success",
                "tool": name,
                "result": result
            }
        except Exception as e:
            err_msg = f"Error executing tool '{name}': {str(e)}"
            logger.error(err_msg, exc_info=True)
            return {
                "status": "error",
                "tool": name,
                "error": str(e)
            }

# Global tool registry singleton instance
tool_registry = ToolRegistry()
