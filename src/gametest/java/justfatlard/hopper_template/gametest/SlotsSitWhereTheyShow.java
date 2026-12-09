package justfatlard.hopper_template.gametest;

import java.util.List;

import justfatlard.pandorical.gametest.Pictures;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerConnection;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.gui.components.inventory.SlotGroup;
import net.minecraft.client.gui.components.inventory.SlotWidget;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;

/**
 * The hopper's Pandorical screen draws and takes clicks on each slot where the slot is. Since 26.4 a slot is drawn,
 * clicked and focused through a widget copied from its position, and Pandorical places its slots after the screen has
 * made those copies: the screen opened with every item invisible and every click landing offscreen.
 */
public final class SlotsSitWhereTheyShow implements FabricClientGameTest {
	private static final long SEED = 20261005L;

	@Override
	public void runTest(ClientGameTestContext context) {
		try (TestSingleplayerContext world = Pictures.world(context, SEED)) {
			TestServerContext server = world.getServer();
			TestServerConnection connection = world.getConnection();

			BlockPos at = server.computeOnServer(s -> {
				BlockPos spawn = connection.getServerPlayer().blockPosition();
				return Pictures.dryGround(s.overworld(), spawn.getX(), spawn.getZ(), 16);
			});
			if (at == null) throw new AssertionError("no dry ground near spawn");

			server.runOnServer(s -> s.overworld().setBlockAndUpdate(at, Blocks.HOPPER.defaultBlockState()));
			Pictures.carry(server, connection, new ItemStack(Items.IRON_INGOT));
			Pictures.open(context, server, connection, at);

			String failure = context.computeOnClient(client -> {
				if (!(client.gui.screen() instanceof AbstractContainerScreen<?> screen)) {
					return "the hopper opened " + client.gui.screen() + ", not a container screen";
				}

				// Each slot's widget sits in the group of its section, and the groups are the screen's children
				List<SlotWidget> widgets = screen.children().stream()
					.filter(SlotGroup.class::isInstance)
					.flatMap(group -> ((SlotGroup) group).children().stream())
					.toList();
				if (widgets.isEmpty()) return "the hopper's screen has no slots";

				SlotWidget first = widgets.getFirst();
				int dx = first.getX() - first.slot().x;
				int dy = first.getY() - first.slot().y;

				for (SlotWidget widget : widgets) {
					if (widget.getX() < 0 || widget.getY() < 0 || widget.getX() >= screen.width || widget.getY() >= screen.height) {
						return "slot " + widget.slot().index + " is drawn offscreen, at " + widget.getX() + "," + widget.getY();
					}
					if (widget.getX() - widget.slot().x != dx || widget.getY() - widget.slot().y != dy) {
						return "slot " + widget.slot().index + " is drawn away from where it is, at " + widget.getX() + "," + widget.getY();
					}
				}

				return null;
			});
			if (failure != null) throw new AssertionError(failure);
		}
		// Closing a world still coming out of a pause deadlocks the harness's own tick lock.
		context.waitTicks(10);
	}
}
