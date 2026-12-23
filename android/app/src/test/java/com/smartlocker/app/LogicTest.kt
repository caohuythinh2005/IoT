package com.smartlocker.app

import com.smartlocker.app.data.*
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LogicTest {
    private val layout = CABINET_PRESETS[0]
    private fun empty(id: Int) = LockerSlot(slotId = id, status = "EMPTY")
    private val allEmpty = (1..4).map(::empty)
    private val box = ItemSize(200.0, 150.0, 100.0)

    @Test fun picksLowestIdAmongEqualCompartments() =
        assertEquals(1, recommend(box, layout, allEmpty, emptySet(), false).best)

    @Test fun skipsReservedAndOpenCompartments() {
        val lockers = listOf(empty(1), empty(2).copy(door = "OPEN"), empty(3), empty(4))
        assertEquals(3, recommend(box, layout, lockers, setOf(1), false).best)
    }

    @Test fun reportsAllBusyWhenItFitsButNothingIsFree() {
        val rec = recommend(box, layout, emptyList(), emptySet(), false)
        assertNull(rec.best)
        assertTrue(rec.allBusy)
    }

    @Test fun uprightAndClearanceAreRespected() {
        val compartment = layout.compartments[0] // 195 × 362.5 × 385
        val tall = ItemSize(100.0, 100.0, 370.0)
        assertTrue(fits(tall, compartment, upright = false))
        assertFalse(fits(tall, compartment, upright = true))
        assertFalse(fits(ItemSize(186.0, 186.0, 186.0), compartment, upright = false))
    }

    @Test fun validationMatchesTheWebEditor() {
        assertTrue(validate(layout, 4).isEmpty())
        assertEquals(3, validate(layout, 1).size)
        val overlap = layout.copy(compartments = listOf(layout.compartments[0], layout.compartments[0].copy(slotId = 2)))
        assertEquals(listOf("setup.errOverlap"), validate(overlap, 4).map { it.key })
        assertEquals(listOf("setup.errEmpty"), validate(layout.copy(compartments = emptyList()), 4).map { it.key })
    }

    @Test fun numbersPrintLikeTheWeb() {
        assertEquals("195×362.5×385 mm", formatMm(layout.compartments[0]))
    }
}
