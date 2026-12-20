let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_manufacturing_asymmetry.csv"), [Delimiter=",", Columns=12, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"N", Int64.Type}, {"UnderpredictionDayWeight", type number}, {"OverpredictionDayWeight", type number}, {"SelectedPenalty", type number}, {"BaselinePenalty", type number}, {"SelectedMeanPenalty", type number}, {"BaselineMeanPenalty", type number}, {"SelectedMinusBaseline", type number}, {"Hypothetical", type logical}, {"Currency", type text}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
