import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { NavBar } from "@web/webclient/navbar/navbar";

patch(NavBar.prototype, {
    setup() {
        super.setup();
        this.orm = useService("orm");
        this.academicYearLabel = "2025/2026";
        this._loadAcademicYear();
    },

    async _loadAcademicYear() {
        try {
            const result = await this.orm.call(
                "master.dashboard",
                "get_current_year_label",
                []
            );
            this.academicYearLabel = result || "2025/2026";
        } catch (e) {
            this.academicYearLabel = "2025/2026";
        }
    },
});
