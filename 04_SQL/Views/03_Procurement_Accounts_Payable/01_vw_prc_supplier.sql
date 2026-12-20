CREATE VIEW "vw_prc_supplier" AS
SELECT
    SupplierID,
    SupplierName,
    City,
    State,
    Country,
    PaymentTerms,
    IsApproved,
    SupplierCategory,
    SupplierRiskRating,
    DefaultCurrency,
    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved
FROM Supplier;
