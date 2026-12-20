let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_procurement_cost.csv"), [Delimiter=",", Columns=18, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"N", Int64.Type}, {"FalseAlertConsequenceUnit", type number}, {"MissedLateErrorWeight", type number}, {"ReviewPerAlertWeight", type number}, {"FrozenSelectedLoss", type number}, {"TrainingPriorLoss", type number}, {"NoAlertReferenceLoss", type number}, {"FrozenLossPer100", type number}, {"TrainingPriorLossPer100", type number}, {"NoAlertLossPer100", type number}, {"SelectedMinusTrainingPrior", type number}, {"SelectedMinusNoAlert", type number}, {"SelectedVersusTrainingPrior", type text}, {"SelectedVersusNoAlert", type text}, {"Currency", type text}, {"Hypothetical", type logical}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
