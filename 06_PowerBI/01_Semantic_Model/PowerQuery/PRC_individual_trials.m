let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_prc_individual_trials.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Group", type text}, {"Features", type text}, {"Repeat", Int64.Type}, {"Seed", Int64.Type}, {"MaxAbsolutePredictionChange", type number}, {"AUCDecrease", type number}, {"BalancedAccuracyDecrease", type number}, {"BrierIncrease", type number}}, "en-US")
in
    Typed
