# Lucky Player - Borderlands: The Pre-Sequel
# - Cada jefe suelta TODO su botín único (legendarias, escudos, class mods...) además de su botín normal.
#   Lee las bolsas del juego en vivo: si otro mod (p. ej. UCP) añade objetos a un jefe, también los suelta.
# - Cada función se puede apagar por separado; apagada, el mod no toca nada de esa parte.
# - Velocidad y salto multiplicados (ajustables).
# - Jefes opcionales (Viuda Negra, Savage Lee, Doc Mercy...) aparecen siempre.
# - Experiencia de misiones y general multiplicada (ajustable).
# - Botón para añadir llaves doradas.
# - Opcional: cada cofre con armas suelta una legendaria (interruptor "Extra loot en cofres").
# - Menú en español o inglés (opción Idioma / Language).
# MIT License (c) 2026 Angel - ver LICENSE
from pathlib import Path
from typing import Any

import unrealsdk
from mods_base import build_mod, BoolOption, ButtonOption, hook, SliderOption, SpinnerOption
from unrealsdk.hooks import Block, Type
from unrealsdk.unreal import BoundFunction, UObject, WrappedStruct

REGISTRO = Path(__file__).parent / "registro.txt"
CALIDAD = 1
BOLSA_ARMAS = "GD_Itempools.WeaponPools.Pool_Weapons_All_06_Legendary"

op_on_jefes = BoolOption("Jefes: soltar su botín único", True,
                         description="Cada jefe suelta todo su botín propio asegurado (o una legendaria al azar si no tiene).")
op_on_extra = BoolOption("Jefes: legendarias extra", True,
                         description="Además de su botín propio, cada jefe suelta TODAS las legendarias de sus bolsas "
                                     "generales (class mod, escudo, granada). Apagado = solo su botín propio.")
op_on_cofres = BoolOption("Extra loot en cofres", True,
                          description="Cada cofre con armas suelta además un arma legendaria. Apagado = cofres normales.")
op_on_raros = BoolOption("Jefes opcionales: aparecer siempre", True,
                         description="La Viuda Negra, Savage Lee, Doc Mercy, McNally... aparecen siempre.")
op_on_vel = BoolOption("Activar velocidad", True, description="Apagado: el mod no toca la velocidad.")
op_on_salto = BoolOption("Activar salto", True, description="Apagado: el mod no toca el salto.")
op_on_xp = BoolOption("Activar experiencia de misiones", True, description="Apagado: el mod no toca la XP de misiones.")
op_on_xp_general = BoolOption("Activar experiencia general", True, description="Apagado: el mod no toca el resto de la XP.")
op_on_llaves = BoolOption("Activar llaves doradas", True, description="Apagado: el botón de llaves no hace nada.")
op_on_mochila = BoolOption("Mochila +200 espacios", True,
                           description="Suma 200 espacios a la mochila. Apagado: vuelve al tamaño normal "
                                       "(lo que sobre no se pierde, pero no podrás recoger más hasta liberar espacio).")
op_vel = SliderOption("Multiplicador de velocidad", 2.0, 1.0, 3.0, 0.5, is_integer=False)
op_salto = SliderOption("Multiplicador de salto", 3.0, 1.0, 3.0, 0.5, is_integer=False)
op_xp = SliderOption("Experiencia recibida por misión", 5.0, 0.1, 5.0, 0.1, is_integer=False,
                     description="Multiplica la experiencia que da cada misión completada.")

op_xp_general = SliderOption("Multiplicador de experiencia en general", 1, 1, 10, 1,
                             description="Experiencia de todo lo que no sea misiones: matar, cofres, desafíos...")

op_llaves = SliderOption("Llaves doradas a añadir", 10, 1, 100, 1,
                         description="Cuántas llaves doradas da el botón de abajo.")


FUENTE_LLAVES = 77  # fuente propia: no se mezcla con las de SHiFT (fuente 0) ni las de DLC


def _guardar_llaves(pc: UObject) -> None:
    """Escribe la lista de llaves en el perfil (si no, podrían perderse al cerrar el juego)."""
    func = pc.GetAllAcquiredGoldenKeyData
    params = [(f.Name, f.Class.Name) for f in func.func._fields()]
    args = {n: [] for n, c in params if c == "ArrayProperty"}
    ret = func(**args)
    lista = None
    for v in (ret if isinstance(ret, tuple) else (ret,)):
        if v is not None and not isinstance(v, (int, float, bool, str)):
            lista = list(v)
    if lista is None:
        raise RuntimeError(f"no pude leer la lista de llaves: {ret!r}")
    pc.WriteGoldenKeyListToProfile(FullKeyList=lista)
    log(f"Llaves guardadas en el perfil ({len(lista)} entradas)")


def _dar_llaves(_b: Any = None) -> None:
    if not op_on_llaves.value:
        log("Llaves doradas desactivadas en las opciones", consola=True)
        return
    cantidad = int(op_llaves.value)
    for pc in unrealsdk.find_all("WillowPlayerController", exact=False):
        if pc.Pawn is None:
            continue
        try:
            func = pc.AddGoldenKeysFromSource
            params = [(f.Name, f.Class.Name) for f in func.func._fields()]
            enteros = [n for n, c in params if c in ("IntProperty", "ByteProperty") and n != "ReturnValue"]
            if len(enteros) < 2:
                log("ERROR llaves: firma inesperada, no se añadió nada", consola=True)
                return
            antes = int(pc.GetNumGoldenKeysAvailable())
            fuente = next((n for n in enteros if "source" in n.lower()), enteros[0])
            num = next(n for n in enteros if n != fuente)
            func(**{fuente: FUENTE_LLAVES, num: cantidad})
            _guardar_llaves(pc)
            despues = int(pc.GetNumGoldenKeysAvailable())
            log(f"Llaves doradas: {antes} -> {despues} (+{despues - antes})", consola=True)
            try:
                pc.CheckNotifyNewGoldenKeys()
            except Exception:
                pass
        except Exception as e:
            log(f"ERROR llaves: {e!r}", consola=True)
        return


op_boton_llaves = ButtonOption("Añadir llaves doradas", on_press=_dar_llaves,
                               description="Añade la cantidad elegida arriba.")


# ---------------------------------------------------------------- destrabarse
# Estaciones New-U (donde reapareces). El juego activa la que pasas cerca; el mod recuerda la última.
def _estaciones() -> list[UObject]:
    vistas: dict[str, UObject] = {}
    for clase in ("ResurrectionStation", "WillowResurrectionStation"):
        try:
            for o in unrealsdk.find_all(clase, exact=False):
                ruta = o._path_name()
                if "Default__" not in ruta:
                    vistas[ruta] = o
        except Exception:
            pass
    if not vistas:  # plan B: objetos interactivos con "resurrect"/"newu" en el nombre
        try:
            for o in unrealsdk.find_all("WillowInteractiveObject", exact=False):
                ruta = o._path_name()
                d = str(getattr(o, "InteractiveObjectDefinition", "")).lower()
                if "Default__" not in ruta and any(k in (ruta.lower() + d) for k in ("resurrect", "newu", "new_u")):
                    vistas[ruta] = o
        except Exception:
            pass
    return list(vistas.values())


def _dist2(a: Any, b: Any) -> float:
    return (a.X - b.X) ** 2 + (a.Y - b.Y) ** 2 + (a.Z - b.Z) ** 2


def _recordar_estacion(pawn: UObject) -> None:
    """Cada segundo: si el jugador está cerca (~12 m) de una New-U, esa pasa a ser la última."""
    if _estado.get("estaciones") is None:
        _estado["estaciones"] = _estaciones()
        log(f"Estaciones New-U en el mapa: {len(_estado['estaciones'])}")
    for o in _estado["estaciones"]:
        try:
            if _dist2(o.Location, pawn.Location) < 1200 ** 2:
                if _estado.get("ultima_estacion") is not o:
                    _estado["ultima_estacion"] = o
                    log(f"Última New-U: {o._path_name()}")
                return
        except Exception:
            pass


def _destrabar(_b: Any = None) -> None:
    pawn = _pawn_jugador()
    if pawn is None:
        return
    try:
        destino = _estado.get("ultima_estacion")
        if destino is None:  # aún no pasas por ninguna: la más cercana
            est = _estado.get("estaciones") or _estaciones()
            if est:
                destino = min(est, key=lambda o: _dist2(o.Location, pawn.Location))
        if destino is None:  # mapa sin New-U: el punto de inicio
            destino = next((o for o in unrealsdk.find_all("PlayerStart", exact=False)
                            if "Default__" not in o._path_name()), None)
        if destino is None:
            log("Destrabar: no encontré dónde llevarte", consola=True)
            return
        l = destino.Location
        antes = (pawn.Location.X, pawn.Location.Y, pawn.Location.Z)
        pawn.Velocity = unrealsdk.make_struct("Vector", X=0, Y=0, Z=0)
        ok = False
        # SetLocation falla (devuelve False) si el lugar choca con algo: se prueban varios puntos
        # alrededor de la estación y, si ninguno sirve, se asigna la posición directo.
        for dx, dy, dz in ((150, 0, 120), (-150, 0, 120), (0, 150, 120), (0, -150, 120), (0, 0, 250), (250, 250, 300)):
            v = unrealsdk.make_struct("Vector", X=l.X + dx, Y=l.Y + dy, Z=l.Z + dz)
            try:
                ok = bool(pawn.SetLocation(v))
            except Exception:
                ok = False
            if ok:
                break
        if not ok:
            pawn.Location = unrealsdk.make_struct("Vector", X=l.X + 150, Y=l.Y, Z=l.Z + 250)
        despues = (pawn.Location.X, pawn.Location.Y, pawn.Location.Z)
        log(f"Destrabar: {destino._path_name()} en {(l.X, l.Y, l.Z)}; SetLocation={ok}; "
            f"antes {antes} -> ahora {despues}", consola=True)
    except Exception as e:
        log(f"ERROR destrabar: {e!r}", consola=True)


op_boton_destrabar = ButtonOption("Destrabarse", on_press=_destrabar,
                                  description="Si quedas atascado, te lleva a la última estación New-U por la que pasaste.")

_estado: dict[str, Any] = {"pawn": None, "mision": 0, "generando": False}
_jefes_hechos: set[str] = set()


def log(msg: str, consola: bool = False) -> None:
    if consola or msg.startswith("ERROR"):
        print(f"[LuckyPlayer] {msg}")
    try:
        with REGISTRO.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


# ---------------------------------------------------------------- movimiento
# Se guarda el valor "natural" que pone el juego (caminar, correr, habilidades de velocidad...)
# y se multiplica ese. Si el juego cambia la velocidad, se toma el nuevo valor como natural.
TOPE_NATURAL = {"GroundSpeed": 4.0, "JumpZ": 1.5}  # máximo "normal" respecto al valor de fábrica
_mov: dict[str, dict[str, float]] = {}  # por pawn: valores naturales y aplicados


def _ajustar(pawn: UObject, prop: str, mult: float) -> None:
    d = _mov.setdefault(pawn._path_name(), {})
    actual = float(getattr(pawn, prop))
    if d.get("apl_" + prop) is None or abs(actual - d["apl_" + prop]) > 1:
        # el juego lo cambió (o es la primera vez); tope de seguridad contra acumulación
        base = float(getattr(pawn.Class.ClassDefaultObject, prop))
        tope = base * TOPE_NATURAL[prop] if base > 0 else actual
        d["nat_" + prop] = min(actual, tope)
    deseado = d["nat_" + prop] * mult
    if abs(actual - deseado) > 0.5:
        setattr(pawn, prop, deseado)
    d["apl_" + prop] = deseado


def _soltar_prop(pawn: UObject, prop: str) -> None:
    """Devuelve una sola vez el valor natural de prop y deja de controlarlo."""
    d = _mov.get(pawn._path_name())
    if not d or d.get("apl_" + prop) is None:
        return
    try:
        if abs(float(getattr(pawn, prop)) - d["apl_" + prop]) <= 1:
            setattr(pawn, prop, d["nat_" + prop])
    except Exception:
        pass
    d["apl_" + prop] = None


def _restaurar(pawn: UObject) -> None:
    """Devuelve los valores reales del personaje (no los de fábrica)."""
    d = _mov.get(pawn._path_name(), {})
    for prop in ("GroundSpeed", "JumpZ"):
        try:
            if d.get("apl_" + prop) is not None and d.get("nat_" + prop) is not None and abs(float(getattr(pawn, prop)) - d["apl_" + prop]) <= 1:
                setattr(pawn, prop, d["nat_" + prop])
        except Exception:
            pass


@hook("WillowGame.WillowPlayerController:PlayerTick", Type.POST)
def on_tick(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    pawn = obj.Pawn
    if pawn is None:
        return
    try:
        mapa = obj.WorldInfo.GetMapName(True)
        # Al salir al menú y volver al MISMO mapa el nombre no cambia, pero el mundo es otro:
        # se compara también el objeto WorldInfo para reiniciar el estado.
        mundo = obj.WorldInfo
        if mapa != _estado.get("mapa") or mundo != _estado.get("mundo"):
            _estado["mapa"] = mapa
            _estado["mundo"] = mundo
            _estado["ult_guaridas"] = -99
            _estado["informadas"] = set()
            _estado["encendidas"] = set()
            _estado["estaciones"] = None
            _estado["ultima_estacion"] = None
            _jefes_hechos.clear()
            _cofres_hechos.clear()
            log(f"--- Mapa: {mapa}")
        ahora = obj.WorldInfo.TimeSeconds
        ult = _estado.get("ult_guaridas", -99)
        if op_on_jefes.value and (ahora < _estado.get("ult_guion", -99) or ahora - _estado.get("ult_guion", -99) > 1):
            _estado["ult_guion"] = ahora
            _vigilar_jefes_guion()
        if ahora < _estado.get("ult_newu", -99) or ahora - _estado.get("ult_newu", -99) > 1:
            _estado["ult_newu"] = ahora
            _recordar_estacion(pawn)
            _mochila(obj)
        if op_on_raros.value and (ahora < ult or ahora - ult > 3):  # el reloj vuelve a 0 al recargar
            _estado["ult_guaridas"] = ahora
            _activar_guaridas_raras()
    except Exception as e:
        log(f"ERROR apariciones: {e!r}")
    # Solo el personaje: nunca el vehículo (Runner, Technical...)
    if "Vehicle" in pawn.Class.Name:
        return
    try:
        if pawn is not _estado["pawn"]:
            if len(_mov) > 50:
                _mov.clear()
            _estado["pawn"] = pawn
        # Apagado = no se toca: se devuelve una vez el valor natural y después nada.
        for prop, on, mult in (("GroundSpeed", op_on_vel.value, op_vel.value),
                               ("JumpZ", op_on_salto.value, op_salto.value)):
            if on:
                _ajustar(pawn, prop, mult)
            else:
                _soltar_prop(pawn, prop)
    except Exception as e:
        log(f"ERROR movimiento: {e!r}")


MOCHILA_EXTRA = 200


def _mochila(pc: UObject) -> None:
    """Suma 200 espacios a la mochila. Recuerda la base del juego (cambia al comprar mejoras SDU)."""
    try:
        inv = pc.GetPawnInventoryManager()
    except Exception:
        inv = None
    if inv is None:
        return
    actual = int(inv.InventorySlotMax_Misc)
    puesto = _estado.get("mochila_puesta")
    if puesto is None or actual < puesto - MOCHILA_EXTRA // 2:
        # valor del juego sin el extra (inicio, mapa nuevo, partida cargada)
        _estado["mochila_base"] = actual
    elif actual != puesto:
        # Mejora SDU comprada: el juego SUMA la mejora sobre el valor que puso el mod (242 = 39 + 200 + 3).
        # Antes se tomaba 242 como base y se volvía a sumar 200 cada vez (llegó a 1054).
        extra_actual = MOCHILA_EXTRA if puesto != _estado.get("mochila_base") else 0
        _estado["mochila_base"] = actual - extra_actual
    base = _estado["mochila_base"]
    deseado = base + MOCHILA_EXTRA if op_on_mochila.value else base
    if actual != deseado:
        inv.InventorySlotMax_Misc = deseado
        log(f"Mochila: {actual} -> {deseado} (base {base})")
    _estado["mochila_puesta"] = deseado


# ---------------------------------------------------------------- jefes opcionales (raros) al 100 %
# SOLO jefes opcionales conocidos. Nunca encender guaridas "Unique" genéricas: en la historia hay
# personajes (p. ej. Roland en el Ep13) con guaridas "Unique" que el guion enciende/apaga.
RAROS: tuple[str, ...] = ()  # TPS: se completan con el registro de pruebas


def _activar_guaridas_raras() -> None:
    """Cada jefe tiene su guarida ("Unique"). Las de los jefes opcionales vienen apagadas
    y el mapa las enciende al azar: encendemos las de la lista RAROS (nunca personajes de la historia)."""
    raros = list(RAROS)
    # Si un jefe tiene varias guaridas posibles, se encienden todas (decisión del autor: más legendarias).
    for den in unrealsdk.find_all("PopulationOpportunityDen", exact=False):
        try:
            if den.IsEnabled or den.PopulationDef is None:
                continue
            ruta = den.PopulationDef._path_name()
            nombre = ruta.lower().replace("_", "")
            if "unique" not in nombre or not any(r in nombre for r in raros):
                continue
            # El mapa vuelve a apagar la guarida al rato (pasó con la Viuda Negra): se re-enciende
            # mientras el jefe no haya salido todavía en esta visita (NumTotalActors == 0).
            if int(den.SpawnData.NumTotalActors) > 0:
                continue
            ya = _estado.setdefault("encendidas", set())
            clave = den._path_name()
            # Función oficial del juego (avisa al sistema de población); si falla, solo la bandera.
            try:
                den.SetEnabledStatus(True)
            except Exception:
                den.IsEnabled = True
            if clave in ya:
                continue
            ya.add(clave)
            log(f"Guarida encendida: {den._path_name()} ({den.PopulationDef._path_name()})", consola=True)
        except Exception as e:
            log(f"ERROR guarida: {e!r}")


# ---------------------------------------------------------------- botín
_op_avisado: list[int] = []


def _nivel_op(pc: UObject) -> int:
    """Nivel Overpower (OP) activo; 0 si no hay o no se puede leer."""
    fuentes = [pc, getattr(pc, "PlayerReplicationInfo", None)]
    try:
        wi = unrealsdk.find_all("WorldInfo", exact=False)
        for w in wi:
            fuentes += [getattr(w, "GRI", None), getattr(w, "Game", None)]
            break
    except Exception:
        pass
    for f in fuentes:
        if f is None:
            continue
        for metodo in ("GetCurrentOverpowerLevel", "GetOverpowerLevel"):
            try:
                v = int(getattr(f, metodo)())
                if 0 <= v <= 20:
                    return v
            except Exception:
                pass
        for campo in ("CurrentOverpowerLevel", "OverpowerLevel", "ActiveOverpowerLevel"):
            try:
                v = int(getattr(f, campo))
                if 0 <= v <= 20:
                    return v
            except Exception:
                pass
    return 0


def _nivel_jugador(defecto: int = 1) -> int:
    """Nivel del jugador + nivel OP (en OP 10 el botín sale de nivel 90)."""
    try:
        for pc in unrealsdk.find_all("WillowPlayerController", exact=False):
            if pc.Pawn is not None:
                base = int(pc.Pawn.GetExpLevel())
                op = _nivel_op(pc) if base >= 80 else 0
                if op and op not in _op_avisado:
                    _op_avisado.append(op)
                    log(f"Nivel OP detectado: {op} -> botín nivel {base + op}")
                return base + op
    except Exception:
        pass
    return defecto


def _generar_una_vez(bolsa: UObject, contexto: UObject, nivel: int) -> list[UObject]:
    cdo = unrealsdk.find_class("ItemPool").ClassDefaultObject
    ret = cdo.SpawnBalancedInventoryFromPool(
        Definition=bolsa, GameStage=nivel, AwesomeLevel=CALIDAD,
        ContextSource=contexto, SpawnedInventory=[], OuterPoolChance=1.0)
    items: list[UObject] = []
    for v in (ret if isinstance(ret, tuple) else (ret,)):
        try:
            items += [x for x in v if isinstance(x, UObject)]
        except TypeError:
            pass
    return items


def _naranja_de(ruta: str, contexto: UObject, nivel: int) -> UObject | None:
    """En BL2 la bolsa de legendarias siempre da naranja."""
    try:
        bolsa = unrealsdk.find_object("ItemPoolDefinition", ruta)
    except Exception:
        bolsa = None
    if bolsa is None:
        log(f"ERROR: no encontré la bolsa {ruta}")
        return None
    _estado["generando"] = True
    try:
        # Reintenta muchas veces; si falla, prueba con el jugador como contexto y con nivel 1 o más.
        intentos = [(contexto, nivel)] * 20
        jug = _pawn_jugador()
        if jug is not None:
            intentos += [(jug, nivel)] * 10
        intentos += [(contexto, max(1, nivel + d)) for d in (1, 2, 3, 5)] * 3
        for ctx, niv in intentos:
            items = _generar_una_vez(bolsa, ctx, niv)
            if items:
                for extra in items[1:]:
                    extra.Destroy()
                return items[0]
    finally:
        _estado["generando"] = False
    log(f"ERROR: la bolsa {ruta} no generó nada")
    return None


def _soltar(item: UObject, lugar: UObject, alto: float = 40, hacia_jugador: float = 0) -> None:
    """Suelta el ítem casi quieto (con 250 rebotaba y se perdía); opcionalmente corrido hacia el jugador."""
    loc = lugar.Location
    x, y = loc.X, loc.Y
    pj = _pawn_jugador() if hacia_jugador else None
    if pj is not None:
        dx, dy = pj.Location.X - x, pj.Location.Y - y
        d = (dx * dx + dy * dy) ** 0.5
        if d > 1:
            paso = min(hacia_jugador, d * 0.5)
            x, y = x + dx / d * paso, y + dy / d * paso
    item.DropFrom(unrealsdk.make_struct("Vector", X=x, Y=y, Z=loc.Z + alto),
                  unrealsdk.make_struct("Vector", X=0, Y=0, Z=120))


# ---------------------------------------------------------------- jefes
JEFES = (  # Borderlands: The Pre-Sequel (fragmentos; se confirman con el registro de pruebas)
         "deadlift", "bosun", "redbelly", "red_belly", "kraggon", "badasskraggon", "constructor", "rampant",
         "felicity", "zarpedon", "sentinel", "iwajira", "raumkampfjet", "kampfjet", "ophaboss", "kerblaster",
         "flameknuckle", "flame_knuckle", "pawnbalancenel", "smasher", "lazlo", "thorson", "mccloud",
         "giantshuggurath", "shuggurath", "voltron", "fatbastard", "darksiren", "tumbaa", "dahlcommander",
         "shadowtrap", "subboss", "clappy", "claptrapvirus", "holodome", "eleanor", "jack_doppel", "hologramjack", "superbadass", "ultimatebadass",
         # (2026-12-09) hallados con la auditoría de los 59 mapas
         "bruce", "torkdredger", "dahljetfighter", "eghood", "clapl3k", "minidestroyer",
         "rockzilla", "lavazilla", "frostzilla", "elementalspitterbadass",
         # (2026-12-10) jefe final: la Sentinel (fase 1) y la Sentinel Empírea (fase 2), y sus versiones raid
         "finalbosscork", "raidbosscork", "fbcbig")


def _balance(pawn: UObject) -> str:
    """Balance del enemigo; si no tiene (el Guerrero), su arquetipo (GD_FinalBoss...)."""
    try:
        bal = pawn.BalanceDefinitionState.BalanceDefinition
        if bal is not None:
            return bal._path_name()
    except Exception:
        pass
    try:
        arq = pawn.ObjectArchetype
        if arq is not None and arq._path_name().startswith("GD_"):
            return arq._path_name()
    except Exception:
        pass
    return ""


# Enemigos comunes que coinciden por nombre con la lista (hallados con la auditoría de todos los mapas):
# esbirros de jefes, torretas, "Chubby", Loot Midgets, threshers/tentáculos y dragones que no son jefes.
EXCLUIR = ("chubby", "lootmidget", "jimmy", "matchstick", "tentacle", "sorcererbadass", "pawnbalancesorcerer",
           "foremanturret", "bunkerbossgun", "gyrocopter", "bunkerloader", "jackclone", "jackdeployable",
           "jackshieldprobe", "jacksbodydouble", "jackfight", "laneydwarf", "rakkmanbadass", "rakkmandrone",
           "zafordgrunt", "hodunkgrunt", "sewerpipe", "flyingonly", "groundonly", "freewilly", "pawnbalancethresher",
           "midgetbosun", "psychobosun", "banditbosun",
           "kraggonspawnproxy")  # TPS: esbirros de Bosun; Kraggon_SpawnProxy = kraggons comunes


FINAL_ESBIRROS = ("fbcbigface", "fbcbigraidface", "fbcbigblackhole", "fbcbigguardian", "fbcbigseraguardian")


def _excluido(pawn: UObject) -> bool:
    plano = _balance(pawn).lower().replace("_", "").replace("-", "")
    if "tentacle" in plano:  # tentáculos de Terramorphous (PawnBalance_TentacleRaid*): no son jefes
        return True
    if any(x in plano for x in FINAL_ESBIRROS):  # caras, agujero negro y guardianes del jefe final (también en raid)
        return True
    if "raid" in plano:  # jefes de raid (Terramorphous = PawnBalance_ThresherRaid): nunca excluidos
        return False
    return any(x in plano for x in EXCLUIR)


def _en_lista_de_jefes(pawn: UObject) -> bool:
    """Solo mira el balance del enemigo (no el nombre del mapa: "Boss_Cliffs" engañaba)."""
    plano = _balance(pawn).lower().replace("_", "")
    return bool(plano) and any(j.replace("_", "") in plano for j in JEFES)


def _es_jefe(pawn: UObject) -> bool:
    ruta = _balance(pawn).lower()
    if "npc" in ruta or _excluido(pawn):  # aliados/personajes (p. ej. Lilith) y enemigos comunes
        return False
    return ".unique." in ruta or ".uniques." in ruta or _en_lista_de_jefes(pawn)  # TPS usa "Uniques"


JEFE_FINAL = ("finalbosscork", "raidbosscork", "fbcbig", "sentinel")


def _muerte(pawn: UObject) -> None:
    clave = pawn._path_name()
    if clave in _jefes_hechos:
        return
    if not op_on_jefes.value or not _es_jefe(pawn):
        return
    _jefes_hechos.add(clave)
    log(f"Jefe detectado: {clave} ({_balance(pawn)})")
    if len(_jefes_hechos) > 500:
        _jefes_hechos.clear()
    # El jefe ya tiene el nivel OP (80 + OP): usar el mayor por si no se pudo leer el OP.
    try:
        nivel_jefe = int(pawn.GetExpLevel())
    except Exception:
        nivel_jefe = 1
    nivel = max(_nivel_jugador(nivel_jefe), nivel_jefe)
    botin = _botin_propio_del_jefe(pawn, nivel)
    if not botin:
        # Todo jefe suelta algo: si no tiene botín único propio (o no se pudo fabricar), una legendaria al azar.
        log(f"Jefe {clave} ({_balance(pawn)}): sin botín único propio, uso una legendaria al azar", consola=True)
        arma = _naranja_de(BOLSA_ARMAS, pawn, nivel)
        botin = [arma] if arma is not None else []
    # Jefe final (Opha / Sentinel): siempre al menos un arma legendaria además de su botín.
    bal = _balance(pawn).lower()
    if any(k in bal for k in JEFE_FINAL) and not any(it.Class.Name == "WillowWeapon" for it in botin):
        arma = _naranja_de(BOLSA_ARMAS, pawn, nivel)
        if arma is not None:
            botin.insert(0, arma)
            log(f"Jefe final {clave}: arma legendaria asegurada", consola=True)
    # Siempre junto al jugador: donde muere el jefe puede quedar tapado o caer por un borde.
    lugar = _pawn_jugador() or pawn
    for i, it in enumerate(botin):
        _soltar(it, lugar, alto=40 + 25 * i)
        log(f"Jefe {clave}: {it.DefinitionData.BalanceDefinition}", consola=True)


def _pawn_jugador() -> UObject | None:
    for pc in unrealsdk.find_all("WillowPlayerController", exact=False):
        if pc.Pawn is not None:
            return pc.Pawn
    return None


# ---------------------------------------------------------------- legendaria propia de cada jefe
# Lo que no es "equipo" (munición, dinero, vida, eridio, cristales seraph) no se cuenta como botín del jefe.
NO_EQUIPO = ("ammo", "money", "cash", "health", "eridium", "currency", "seraphcrystal", "torguetoken",
             "moonstone", "pickup_", "buckup", "buffdrink",
             "_skin_", "_head_", "skins.", "heads.", "customization")  # aspectos y cabezas: no son equipo


def _es_unico(bal: UObject) -> bool:
    """En las bolsas PROPIAS del jefe todo el equipo es suyo: armas, escudos, granadas, class mods, reliquias."""
    ruta = bal._path_name().lower()
    return not any(n in ruta for n in NO_EQUIPO)


# Jefes por guion: su botín no está asignado al jefe, sino en bolsas que usa el guion de su muerte.
# Se buscan entre TODAS las bolsas cargadas del juego por estas palabras.
BUSCAR_BOLSAS = {
    "sentinel": ("sentinel",),
    }


# Palabras que no identifican a un jefe concreto (se ignoran al sacar las claves del nombre).
NO_CLAVE = {"pawnbalance", "pawn", "balance", "boss", "unique", "raid", "the", "badass", "super", "ultimate",
            "hyperion", "bandit", "nomad", "psycho", "goliath", "marauder", "midget", "population", "character",
            "enemy", "final", "mini", "elite", "chief", "captain", "general", "loot", "orchid", "iris", "sage",
            "dlc", "tulip", "lilac", "gladiolus", "aster", "hector", "fire", "ice", "shock", "slag", "corrosive",
            "primal", "beast", "skag", "rakk", "spiderant", "stalker", "varkid", "loader", "surveyor", "bullymong",
            "crystalisk", "creeper", "yeti", "dragon", "knight", "orc", "golem", "spider", "wyvern", "treant"}


def _claves_del_jefe(pawn: UObject) -> tuple[str, ...]:
    """Del nombre interno del jefe (PawnBalance_HyperionBunkerBoss) saca palabras clave ("bunker")."""
    import re
    bal = _balance(pawn)
    for k, v in BUSCAR_BOLSAS.items():
        if k in bal.lower():
            return v
    ultimo = bal.split(".")[-1]
    trozos = []
    for t in re.split(r"[_\-\d]+", ultimo):
        trozos += re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", t)
    return tuple(dict.fromkeys(t.lower() for t in trozos if len(t) >= 4 and t.lower() not in NO_CLAVE))


def _bolsas_por_nombre(pawn: UObject) -> list[UObject]:
    """Bolsas de botín de jefes/guiones ("Runnables") cuyo nombre contiene una clave del jefe."""
    claves = _claves_del_jefe(pawn)
    if not claves:
        return []
    halladas = []
    for b in unrealsdk.find_all("ItemPoolDefinition", exact=False):
        try:
            ruta = b._path_name()
            r = ruta.lower()
            if r.startswith("default__") or ".runnables." not in r:
                continue
            if not any(c in r.split(".")[-1] for c in claves):
                continue
            halladas.append(b)
        except Exception:
            pass
    log(f"Bolsas del juego para {_balance(pawn)} (claves {claves}): {[b._path_name() for b in halladas]}")
    return halladas


def _bolsas_del_jefe(pawn: UObject) -> list[UObject]:
    """Todas las bolsas de botín que el juego asigna a este jefe (y, si muere por guion, las de su guion)."""
    bolsas: list[UObject] = list(_bolsas_por_nombre(pawn))
    origenes = [pawn]
    try:
        bal = pawn.BalanceDefinitionState.BalanceDefinition
        if bal is not None:
            origenes.append(bal)
            for pt in getattr(bal, "PlayThroughs", []) or []:
                for info in getattr(pt, "CustomItemPoolList", []) or []:
                    if getattr(info, "ItemPool", None) is not None:
                        bolsas.append(info.ItemPool)
    except Exception as e:
        log(f"ERROR leyendo balance del jefe: {e!r}")
    for o in origenes:
        for campo in ("ItemPoolList", "DefaultItemPoolList"):
            try:
                for info in getattr(o, campo, []) or []:
                    if getattr(info, "ItemPool", None) is not None:
                        bolsas.append(info.ItemPool)
            except Exception:
                pass
    return bolsas


GENERICAS = ("weaponpools", "pool_weapons_all", "shieldpools", "grenademodpools", "classmodpools",
             "artifactpools", "ammodroppools", "ammopools", "moneypools", "healthpools", "eridiumpools",
             "lootablepools", "enemyuse", "itempools.pool_", "gemstone")


def _generica(ruta: str) -> bool:
    """Bolsas que valen para todo el juego (todas las armas, todas las legendarias...): no son botín propio."""
    r = ruta.lower()
    # OJO: muchas bolsas propias de jefes viven en GD_Itempools.Runnables (no son genéricas).
    return any(g in r for g in GENERICAS)


def _buscar_unicos(bolsa: UObject, vistas: set[str], hallado: list, genericas: list) -> None:
    """Recorre la bolsa y sus sub-bolsas: guarda (sub-bolsa, objeto) por cada objeto único.
    Las sub-bolsas genéricas de rareza alta (p. ej. class mod legendario) se guardan para sacar una pieza."""
    clave = bolsa._path_name()
    if clave in vistas or len(vistas) > 400:
        return
    vistas.add(clave)
    if _generica(clave):
        r = clave.lower()
        # Sub-bolsas genéricas de rareza alta que el jefe tiene asignadas (class mod / escudo / granada
        # legendaria...): se saca una pieza de cada una. Las de armas al azar no, ya hay armas propias.
        # "_05_" NO: en BL2 es morado (muy raro), no legendario.
        if any(k in r for k in ("legendary", "_06_", "seraph", "pearl")) and "weap" not in r:
            genericas.append(bolsa)
        return
    for entrada in getattr(bolsa, "BalancedItems", []) or []:
        inv = getattr(entrada, "InvBalanceDefinition", None)
        if inv is not None and _es_unico(inv):
            hallado.append((bolsa, inv))
        sub = getattr(entrada, "ItmPoolDefinition", None)
        if sub is not None:
            _buscar_unicos(sub, vistas, hallado, genericas)


# Jefes cuyo botín se reparte por guion (sus bolsas vienen vacías). Fuente: comunidad BL2.
# Cada entrada: (bolsas candidatas, trozos del nombre del objeto). Se suelta UNA pieza de cada objeto.
BOLSAS_ESCUDOS = ("GD_Itempools.ShieldPools.Pool_Shields_All_06_Legendary",
                  "GD_Itempools.ShieldPools.Pool_Shields_All_05_Legendary",
                  "GD_Itempools.ShieldPools.Pool_Shields_Standard_06_Legendary")
FIJAS: dict = {}  # TPS: sin botín fijo conocido todavía


def _fabricar_por_nombre(rutas: tuple, trozos: tuple, pawn: UObject, nivel: int) -> UObject | None:
    for ruta in rutas:
        try:
            bolsa = unrealsdk.find_object("ItemPoolDefinition", ruta)
        except Exception:
            bolsa = None
        if bolsa is None:
            continue
        for _ in range(400):
            elegido = None
            for it in _generar_una_vez(bolsa, pawn, nivel):
                nombre = it.DefinitionData.BalanceDefinition._path_name().lower()
                if elegido is None and any(t.lower() in nombre for t in trozos):
                    elegido = it
                else:
                    it.Destroy()
            if elegido is not None:
                return elegido
    log(f"ERROR: no salió ninguna de {trozos} en {rutas}")
    return None


def _botin_fijo(pawn: UObject, nivel: int) -> list[UObject]:
    bal = _balance(pawn).lower()
    lista = next((v for k, v in FIJAS.items() if k in bal), None)
    if not lista:
        return []
    botin: list[UObject] = []
    _estado["generando"] = True
    try:
        for rutas, trozos in lista:
            if rutas == (BOLSA_ARMAS,) and len(trozos) > 1 and "finalboss" in bal:
                # El Guerrero: una de sus tres armas (como antes)
                it = _fabricar_por_nombre(rutas, trozos, pawn, nivel)
                if it is not None:
                    botin.append(it)
                continue
            for t in trozos:
                it = _fabricar_por_nombre(rutas, (t,), pawn, nivel)
                if it is not None:
                    botin.append(it)
    finally:
        _estado["generando"] = False
    return botin


def _fabricar(bolsa: UObject, objetivo: UObject, pawn: UObject, nivel: int, intentos: int = 150) -> UObject | None:
    for _ in range(intentos):
        hallado = None
        for it in _generar_una_vez(bolsa, pawn, nivel):
            if hallado is None and it.DefinitionData.BalanceDefinition == objetivo:
                hallado = it
            else:
                it.Destroy()  # también lo que sobra de la tanda (antes podía quedar suelto y duplicar)
        if hallado is not None:
            return hallado
    return None


def _botin_propio_del_jefe(pawn: UObject, nivel: int) -> list[UObject]:
    """Una pieza de CADA objeto único del jefe (Terramorphous: escudos, class mod, Pitchfork...)."""
    hallado: list = []
    genericas: list = []
    vistas: set[str] = set()
    for b in _bolsas_del_jefe(pawn):
        _buscar_unicos(b, vistas, hallado, genericas)
    botin: list[UObject] = []
    _estado["generando"] = True
    try:
        hechos: set[str] = set()
        for bolsa, objetivo in hallado:
            ruta = objetivo._path_name()
            if ruta in hechos or len(hechos) >= 20:  # tope de seguridad
                continue
            hechos.add(ruta)
            it = _fabricar(bolsa, objetivo, pawn, nivel)
            if it is not None:
                botin.append(it)
            else:
                log(f"ERROR: no pude fabricar {ruta}")
        # Las bolsas genéricas (class mod/escudo/granada legendaria al azar) solo si el jefe NO tiene
        # equipo propio: Henry soltaba su Cradle + legendarias y moradas de más.
        # Bolsas generales (class mod/escudo/granada legendaria al azar): con equipo propio solo si el
        # interruptor "legendarias extra" está encendido (Henry soltaba de más). Sin equipo propio, siempre.
        if hechos and not op_on_extra.value:
            log(f"Jefe con equipo propio: legendarias extra apagadas, ignoro {len(genericas)} bolsas genéricas")
            genericas = []
        for g in genericas:  # TPS: todas las bolsas legendarias del jefe, sin tope de 3
            items = _generar_una_vez(g, pawn, nivel)
            elegido = None
            for it in items:
                ruta = it.DefinitionData.BalanceDefinition._path_name()
                if elegido is None and ruta not in hechos:  # sin repetir lo que ya salió (Cradle doble)
                    elegido = it
                    hechos.add(ruta)
                else:
                    it.Destroy()
            if elegido is not None:
                botin.append(elegido)
    finally:
        _estado["generando"] = False
    if not botin:  # bolsas vacías o sin equipo: lista fija conocida (comunidad)
        botin = _botin_fijo(pawn, nivel)
    return botin


@hook("WillowGame.WillowAIPawn:Died", Type.POST)
def on_died(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    try:
        _muerte(obj)
    except Exception as e:
        log(f"ERROR jefe: {e!r}")


@hook("Engine.Pawn:Died", Type.POST)
def on_died_generico(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    try:
        if obj.Class.Name != "WillowPlayerPawn" and "Player" not in obj.Class.Name:
            _muerte(obj)
    except Exception as e:
        log(f"ERROR jefe (genérico): {e!r}")


GUION = ("sentinel", "finalbosscork", "raidbosscork", "fbcbig")


def _vida(p: UObject) -> float | None:
    """Vida actual del enemigo. En BL2 el campo Health no existe en WillowAIPawn: se usa GetHealth()."""
    for f in ("GetHealth", "GetCurrentHealth"):
        try:
            return float(getattr(p, f)())
        except Exception:
            pass
    try:
        return float(p.Health)
    except Exception:
        return None


def _vida_max(p: UObject) -> float | None:
    for f in ("GetMaxHealth", "GetHealthMax"):
        try:
            return float(getattr(p, f)())
        except Exception:
            pass
    return None


def _muerto(p: UObject) -> bool:
    v = _vida(p)
    if v is not None and v <= 0:
        return True
    # Los jefes por guion (BNK-3R) pueden quedar con un mínimo de vida mientras corre su animación de muerte.
    m = _vida_max(p)
    if v is not None and m and v <= m * 0.005:
        return True
    for f in ("IsDead",):
        try:
            if getattr(p, f)():
                return True
        except Exception:
            pass
    try:
        return not p.IsAliveAndWell()
    except Exception:
        return False


def _vigilar_jefes_guion() -> None:
    """El BNK-3R no muere ni se destruye: su cuerpo queda en el mapa con vida 0 mientras el juego
    suelta su botín de a poco. Cada segundo se buscan jefes por guion con vida 0 que no se hayan contado."""
    for p in unrealsdk.find_all("WillowAIPawn", exact=False):
        try:
            if p.Name.startswith("Default__") or p._path_name() in _jefes_hechos:
                continue
            bal = _balance(p).lower()
            if not any(k in bal for k in GUION) or "gun" in bal or "gyrocopter" in bal:
                continue
            if not _muerto(p):
                continue
            log(f"Jefe por guion muerto: {p._path_name()} vida={_vida(p)}")
            _muerte(p)
        except Exception as e:
            log(f"ERROR vigilando jefes por guion: {e!r}")


@hook("WillowGame.WillowAIPawn:Destroyed", Type.PRE)
def on_destruido(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    """Algunos jefes (el Guerrero) no pasan por Died: mueren por guion y luego se destruyen."""
    try:
        bal = _balance(obj).lower()
        if not bal or obj._path_name() in _jefes_hechos:
            return
        # El Guerrero y el BNK-3R mueren con animación propia (por guion): al destruirse ya están muertos.
        muerto = _muerto(obj) or any(k in bal for k in GUION)
        if muerto:
            _muerte(obj)
    except Exception as e:
        log(f"ERROR jefe (destruido): {e!r}")


@hook("WillowGame.WillowAIPawn:PlayDying", Type.POST)
def on_playdying(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    try:
        _muerte(obj)
    except Exception as e:
        log(f"ERROR jefe: {e!r}")


# ---------------------------------------------------------------- experiencia de misiones

# ---------------------------------------------------------------- cofres (interruptor "Extra loot en cofres")
_cofres_hechos: set[str] = set()


def _cofre_de(pickup: UObject, args: WrappedStruct) -> UObject | None:
    for f in args._type._fields():
        v = getattr(args, f.Name, None)
        if isinstance(v, UObject) and "InteractiveObject" in v.Class.Name:
            return v
    base = getattr(pickup, "Base", None)
    if base is not None and "InteractiveObject" in base.Class.Name:
        return base
    return None


def _cofre_con_armas(obj: UObject) -> bool:
    try:
        ruta = obj.InteractiveObjectDefinition._path_name().lower()
    except Exception:
        return False
    return ("chest" in ruta or "lootable" in ruta or "box" in ruta) and "weap" in ruta


@hook("WillowGame.WillowInteractiveObject:UsedBy", Type.POST)
def on_usar_cofre(obj: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    if not op_on_cofres.value:
        return
    try:
        if not _cofre_con_armas(obj):
            return
        clave = obj._path_name()
        if clave in _cofres_hechos:
            return
        _cofres_hechos.add(clave)
        arma = _naranja_de(BOLSA_ARMAS, obj, _nivel_jugador())
        if arma is not None:
            _soltar(arma, obj, alto=60, hacia_jugador=80)
            log(f"Cofre (al abrir) {clave}: {arma.DefinitionData.BalanceDefinition}", consola=True)
    except Exception as e:
        log(f"ERROR cofre al abrir: {e!r}")


@hook("WillowGame.WillowPickup:AttachPickupToWorldBody", Type.POST)
def on_attach_cofre(obj: UObject, args: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    if not op_on_cofres.value or _estado["generando"]:
        return
    try:
        inv = getattr(obj, "Inventory", None)
        if inv is None or "Weapon" not in inv.Class.Name:
            return
        cofre = _cofre_de(obj, args)
        if cofre is None:
            return
        try:   # las tragaperras no son cofres (su premio lo maneja el mod Jackpot)
            if "slot" in cofre.InteractiveObjectDefinition._path_name().lower():
                return
        except Exception:
            pass
        clave = cofre._path_name()
        if clave in _cofres_hechos:
            return
        _cofres_hechos.add(clave)
        nivel = int(inv.ExpLevel) if getattr(inv, "ExpLevel", 0) else _nivel_jugador()
        arma = _naranja_de(BOLSA_ARMAS, cofre, nivel)
        if arma is not None:
            _soltar(arma, cofre, alto=60, hacia_jugador=80)
            log(f"Cofre {clave}: arma legendaria", consola=True)
    except Exception as e:
        log(f"ERROR cofre: {e!r}")


@hook("WillowGame.WillowPlayerController:ConditionalGrantRewardsAndCompleteMission", Type.PRE)
def on_mision_pre(_o: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    _estado["mision"] += 1


@hook("WillowGame.WillowPlayerController:ConditionalGrantRewardsAndCompleteMission", Type.POST)
def on_mision_post(_o: UObject, _a: WrappedStruct, _r: Any, _f: BoundFunction) -> None:
    _estado["mision"] = max(0, _estado["mision"] - 1)


@hook("WillowGame.WillowPlayerController:ExpEarn", Type.PRE)
def on_exp(obj: UObject, args: WrappedStruct, _r: Any, _f: BoundFunction) -> Any:
    if _estado.get("dando_xp"):
        return None
    es_mision = _estado["mision"] > 0
    if not (op_on_xp.value if es_mision else op_on_xp_general.value):
        return None
    mult = op_xp.value if es_mision else op_xp_general.value
    if mult == 1:
        return None
    try:
        valores = {f.Name: getattr(args, f.Name) for f in args._type._fields() if f.Name != "ReturnValue"}
        campo = next(f.Name for f in args._type._fields() if f.Class.Name == "IntProperty")
        antes = valores[campo]
        valores[campo] = max(0, int(round(antes * mult)))
        _estado["dando_xp"] = True
        try:
            obj.ExpEarn(**valores)
        finally:
            _estado["dando_xp"] = False
        if es_mision:
            log(f"Misión: experiencia {antes} -> {valores[campo]} (x{mult})", consola=True)
        return Block
    except Exception as e:
        _estado["dando_xp"] = False
        log(f"ERROR experiencia: {e!r}")
        return None


@hook("WillowGame.WillowGameInfo:AwardCombatExperience", Type.PRE)
def on_combate(obj: UObject, args: WrappedStruct, _r: Any, _f: BoundFunction) -> Any:
    mult = op_xp_general.value
    if not op_on_xp_general.value or _estado.get("dando_combate") or mult == 1:
        return None
    try:
        campos = [(f.Name, f.Class.Name) for f in args._type._fields() if f.Name != "ReturnValue"]
        valores = {n: getattr(args, n) for n, _ in campos}
        cambiado = False
        for n, c in campos:
            if c == "IntProperty" and "level" not in n.lower():
                valores[n] = int(round(valores[n] * mult))
                cambiado = True
            elif c == "FloatProperty" and "level" not in n.lower():
                valores[n] = valores[n] * mult
                cambiado = True
        if not cambiado:
            return None
        _estado["dando_combate"] = True
        try:
            obj.AwardCombatExperience(**valores)
        finally:
            _estado["dando_combate"] = False
        return Block
    except Exception as e:
        _estado["dando_combate"] = False
        log(f"ERROR experiencia combate: {e!r}")
        return None


def _al_desactivar() -> None:
    p = _estado["pawn"]
    if p is not None:
        _restaurar(p)
    _estado["pawn"] = None
    _mov.clear()


# ---------------------------------------------------------------- idioma del menú
INGLES = [
    (op_on_jefes, ("Bosses: drop their unique loot",
                  "Every boss drops all its own loot guaranteed (or a random legendary if it has none).")),
    (op_on_extra, ("Bosses: extra legendaries",
                  "Besides its own loot, every boss drops ALL the legendaries from its general pools "
                  "(class mod, shield, grenade). Off = only its own loot.")),
    (op_on_mochila, ("Backpack +200 slots",
                     "Adds 200 backpack slots. Off: back to normal size (extra items are kept, but you "
                     "can't pick up more until you free space).")),
    (op_on_cofres, ("Extra loot in chests",
                   "Every chest with weapons also drops a legendary weapon. Off = normal chests.")),
    (op_on_raros, ("Optional bosses: always spawn",
                  "Black Queen, Savage Lee, Doc Mercy, McNally... always spawn.")),
    (op_on_vel, ("Enable speed", "Off: the mod doesn't touch your speed.")),
    (op_vel, ("Speed multiplier", "")),
    (op_on_salto, ("Enable jump", "Off: the mod doesn't touch your jump.")),
    (op_salto, ("Jump multiplier", "")),
    (op_on_xp, ("Enable mission XP", "Off: the mod doesn't touch mission XP.")),
    (op_xp, ("XP per mission", "Multiplies the XP given by each completed mission.")),
    (op_on_xp_general, ("Enable general XP", "Off: the mod doesn't touch the rest of the XP.")),
    (op_xp_general, ("General XP multiplier", "XP from everything that isn't a mission: kills, chests, challenges...")),
    (op_on_llaves, ("Enable golden keys", "Off: the golden keys button does nothing.")),
    (op_llaves, ("Golden keys to add", "How many golden keys the button below gives.")),
    (op_boton_llaves, ("Add golden keys", "Adds the amount chosen above.")),
    (op_boton_destrabar, ("Get unstuck", "If you get stuck, takes you to the last New-U station you passed.")),
]
ESPANOL = [(o, (o.display_name, o.description)) for o, _ in INGLES]


def _aplicar_idioma(_op: Any, valor: str) -> None:
    tabla = INGLES if valor == "English" else ESPANOL
    for o, (nombre, desc) in tabla:
        o.display_name = nombre
        o.description_title = nombre
        o.description = desc


op_idioma = SpinnerOption("Idioma / Language", "Español", ["Español", "English"], wrap_enabled=True,
                          description="Idioma del menú del mod / Mod menu language. "
                                      "Cierra y vuelve a abrir el menú / Close and reopen the menu.",
                          on_change_anytime=_aplicar_idioma)


try:
    if REGISTRO.exists() and REGISTRO.stat().st_size > 2_000_000:
        REGISTRO.write_text("", encoding="utf-8")
except Exception:
    pass
log("=== Lucky Player TPS cargado 1.0.0")
build_mod(options=[op_idioma, op_on_jefes, op_on_extra, op_on_cofres, op_on_mochila, op_on_vel, op_vel, op_on_salto, op_salto, op_on_xp, op_xp,
                   op_on_xp_general, op_xp_general, op_on_llaves, op_llaves, op_boton_llaves,
                   op_boton_destrabar], on_disable=_al_desactivar)
_aplicar_idioma(op_idioma, op_idioma.value)
