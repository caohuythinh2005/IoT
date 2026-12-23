package com.smartlocker.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.smartlocker.app.data.*
import com.smartlocker.app.ui.*
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        I18n.init(this)
        Backend.init(this)
        enableEdgeToEdge()
        setContent {
            LockerTheme {
                App { darkStatusBar ->
                    val transparent = android.graphics.Color.TRANSPARENT
                    enableEdgeToEdge(statusBarStyle = if (darkStatusBar) SystemBarStyle.dark(transparent)
                        else SystemBarStyle.light(transparent, transparent))
                }
            }
        }
    }
}

@Composable private fun App(onStatusBar: (dark: Boolean) -> Unit) {
    var user by remember { mutableStateOf<Me?>(null) }
    var restoring by remember { mutableStateOf(Backend.token != null) }
    val logout = { Backend.token = null; user = null }
    val scope = rememberCoroutineScope()
    DisposableEffect(Unit) {
        // The interceptor runs off the main thread.
        Backend.onUnauthorized = { scope.launch { logout() } }
        onDispose { Backend.onUnauthorized = {} }
    }
    LaunchedEffect(Unit) {
        if (Backend.token != null) {
            try { user = Backend.api.me() } catch (e: Exception) { Backend.token = null }
            restoring = false
        }
    }
    val me = user
    // The login screen opens with the dark hero, so it needs light status bar icons.
    val dark = !restoring && me == null
    SideEffect { onStatusBar(dark) }
    when {
        restoring -> Box(Modifier.fillMaxSize().background(Palette.bg), Alignment.Center) { Text(t("common.loading")) }
        me == null -> LoginScreen { user = it }
        else -> Shell(me, logout)
    }
}

enum class Screen(val label: String, val icon: ImageVector, val admin: Boolean = false) {
    Overview("nav.overview", Icons.grid),
    Deposit("nav.deposit", Icons.parcel),
    Shipments("nav.shipments", Icons.list),
    Cabinet("nav.cabinet", Icons.cabinet, true),
    Stats("nav.stats", Icons.chart, true),
    Connection("nav.connection", Icons.plug, true),
    Logs("nav.logs", Icons.logs, true),
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable private fun Shell(user: Me, logout: () -> Unit) {
    var screen by remember { mutableStateOf(Screen.Overview) }
    var selected by remember { mutableStateOf<Int?>(null) }
    var panelOpen by remember { mutableStateOf(false) }
    val drawer = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()

    // Shared by the screens and the cabinet panel, like the web's query cache.
    val lockers = rememberPoll("lockers", 3000L) { Backend.api.lockers() }
    val shipments = rememberPoll("shipments", 3000L) { Backend.api.shipments() }
    val cabinet = rememberPoll("cabinet", 60_000L) { Backend.api.cabinet() }

    fun go(next: Screen) { screen = next; selected = null; scope.launch { drawer.close() } }
    BackHandler(drawer.isOpen || screen != Screen.Overview) {
        if (drawer.isOpen) scope.launch { drawer.close() } else go(Screen.Overview)
    }

    ModalNavigationDrawer(drawerState = drawer, drawerContent = {
        ModalDrawerSheet(drawerContainerColor = Palette.side) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(14.dp)) {
                Text(t("app.name"), color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                Text(t("app.tagline"), color = Color(0xFF8B97AD), fontSize = 12.sp)
                Spacer(Modifier.height(14.dp))
                Screen.entries.filter { !it.admin || user.isAdmin }.forEach {
                    NavigationDrawerItem(
                        label = { Text(t(it.label)) }, selected = screen == it, onClick = { go(it) },
                        icon = { Icon(it.icon, null, Modifier.size(20.dp)) },
                        colors = NavigationDrawerItemDefaults.colors(
                            unselectedContainerColor = Color.Transparent, unselectedTextColor = Palette.sideText,
                            unselectedIconColor = Palette.sideText, selectedContainerColor = Color(0xFF1B2B4B),
                            selectedTextColor = Color.White, selectedIconColor = Color.White,
                        ),
                    )
                }
                HorizontalDivider(Modifier.padding(vertical = 12.dp), color = Color.White.copy(alpha = .1f))
                Text(user.username, color = Color.White, fontWeight = FontWeight.Bold)
                Text(t("role.${user.role}"), color = Color(0xFF8B97AD), fontSize = 12.sp)
                LanguageSwitch(Palette.sideText)
                TextButton(logout) {
                    Icon(Icons.logout, null, Modifier.size(18.dp), Palette.sideText)
                    Text("  " + t("nav.logout"), color = Palette.sideText)
                }
            }
        }
    }) {
        Scaffold(
            containerColor = Palette.bg,
            topBar = {
                TopAppBar(
                    title = { Text(t("app.name"), fontSize = 18.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                    navigationIcon = { IconButton({ scope.launch { drawer.open() } }) { Icon(Icons.menu, t("app.name")) } },
                    actions = { IconButton({ panelOpen = true }) { Icon(Icons.cabinet, t("panel.connectedCabinet")) } },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = Palette.surface),
                )
            },
            bottomBar = {
                NavigationBar(containerColor = Palette.surface) {
                    listOf(Screen.Overview, Screen.Deposit, Screen.Shipments).forEach {
                        NavigationBarItem(screen == it, { go(it) }, { Icon(it.icon, null) },
                            label = { Text(t(it.label), maxLines = 1) })
                    }
                }
            },
        ) { padding ->
            Box(Modifier.padding(padding).consumeWindowInsets(padding).imePadding()) {
                val select: (Int) -> Unit = { selected = it }
                when (screen) {
                    Screen.Overview -> OverviewScreen(lockers, shipments, cabinet, select, { go(Screen.Deposit) }, { go(Screen.Shipments) })
                    Screen.Deposit -> DepositScreen(lockers, shipments, cabinet) { go(Screen.Shipments) }
                    Screen.Shipments -> ShipmentsScreen(shipments, select)
                    Screen.Cabinet -> CabinetSetupScreen(cabinet, lockers.data.orEmpty())
                    Screen.Stats -> StatsScreen()
                    Screen.Connection -> ConnectionScreen()
                    Screen.Logs -> LogsScreen()
                }
            }
        }
    }

    if (panelOpen || selected != null) {
        ModalBottomSheet(onDismissRequest = { panelOpen = false; selected = null },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, bottom = 24.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)) {
                ErrorNote(lockers.error ?: cabinet.error)
                val id = selected
                if (id != null) {
                    SlotDetail(id, lockers.data?.find { it.slotId == id }, cabinet.data?.compartments?.find { it.slotId == id },
                        user.isAdmin) { lockers.refresh() }
                }
                CabinetPanel(cabinet.data, lockers.data.orEmpty(), id) { selected = if (selected == it) null else it }
            }
        }
    }
}
